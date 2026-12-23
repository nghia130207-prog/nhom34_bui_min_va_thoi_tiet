import json
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

THU_MUC_GOC = Path(__file__).resolve().parent.parent
THU_MUC_SRC = THU_MUC_GOC / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from bui_min_thoi_tiet import nap_du_lieu
from bui_min_thoi_tiet.cau_hinh import CauHinhDuAn, LoiCauHinhError
from bui_min_thoi_tiet.lop_co_so import LoiNapDuLieuError
from bui_min_thoi_tiet.nap import (
    TrinhNapCSV,
    TrinhNapOpenAQ,
    TrinhNapThoiTiet,
)

THU_MUC_MAU = Path(__file__).parent / "du_lieu_mau"


def _tao_cau_hinh_hop_le() -> dict[str, object]:
    return {
        "duong_dan": {
            "raw": "data/raw",
            "interim": "data/interim",
            "processed": "data/processed",
            "ket_qua": "ket_qua",
            "danh_sach_tram": "data/raw/danh_sach_tram.csv",
        },
        "api_openaq": {"cac_nam": [2022, 2023]},
        "api_open_meteo": {"toa_do": {"Ha Noi": [21.0285, 105.8542]}},
        "lam_sach": {
            "nguong_pm25_an_toan": 35.0,
            "nguong_gio_lang": 6.0,
            "nguong_gio_manh": 15.0,
            "chuan_hoa_thanh_pho": {"Hanoi": "Ha Noi"},
        },
        "seed": 42,
    }


def test_nap_du_lieu_csv_tram() -> None:
    df = nap_du_lieu(THU_MUC_MAU / "danh_sach_tram_mau.csv")
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 8
    for cot in ("vi_tri_id", "ten_tram", "vi_do", "kinh_do", "cam_bien_id"):
        assert cot in df.columns


def test_nap_du_lieu_json_openaq() -> None:
    df = nap_du_lieu(THU_MUC_MAU / "pm25_hanoi_mau.json")
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 8
    assert "value" in df.columns
    assert "period.datetimeFrom.local" in df.columns


def test_nap_du_lieu_json_open_meteo() -> None:
    df = nap_du_lieu(THU_MUC_MAU / "thoi_tiet_ha_noi_mau.json")
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 8
    for cot in ("time", "wind_speed_10m", "precipitation"):
        assert cot in df.columns


def test_trinh_nap_gan_cot_bo_sung() -> None:
    df_csv = TrinhNapCSV(THU_MUC_MAU / "danh_sach_tram_mau.csv").nap()
    assert len(df_csv) == 8

    df_aq = TrinhNapOpenAQ(
        THU_MUC_MAU / "pm25_hanoi_mau.json", cam_bien_id=21632
    ).nap()
    assert (df_aq["cam_bien_id"] == 21632).all()

    df_tt = TrinhNapThoiTiet(
        THU_MUC_MAU / "thoi_tiet_ha_noi_mau.json", thanh_pho="Ha Noi"
    ).nap()
    assert (df_tt["thanh_pho"] == "Ha Noi").all()


def test_nap_du_lieu_thieu_tep(tmp_path: Path) -> None:
    duong_dan = tmp_path / "khong_ton_tai.csv"
    with pytest.raises(LoiNapDuLieuError):
        nap_du_lieu(duong_dan)


@pytest.mark.parametrize(
    "ten_tep, noi_dung",
    [
        ("hong_cu_phap.json", "{du lieu bi cat do"),
        (
            "thoi_tiet_lech_do_dai.json",
            json.dumps(
                {
                    "hourly": {
                        "time": ["2022-01-01T00:00", "2022-01-01T01:00"],
                        "wind_speed_10m": [3.2],
                    }
                }
            ),
        ),
        ("thoi_tiet_sai_kieu.json", json.dumps({"hourly": "khong_phai_dict"})),
    ],
)
def test_nap_du_lieu_json_hong_cau_truc(
    tmp_path: Path, ten_tep: str, noi_dung: str
) -> None:
    tep = tmp_path / ten_tep
    tep.write_text(noi_dung, encoding="utf-8")
    with pytest.raises(LoiNapDuLieuError):
        nap_du_lieu(tep)


def test_trinh_nap_thoi_tiet_thieu_khoa_hourly(tmp_path: Path) -> None:
    tep = tmp_path / "khong_co_hourly.json"
    tep.write_text(json.dumps({"latitude": 21.0}), encoding="utf-8")
    with pytest.raises(LoiNapDuLieuError):
        TrinhNapThoiTiet(tep).nap()


@pytest.mark.parametrize("ten_tep", ["ghi_chu.txt", "bang_tinh.xlsx"])
def test_nap_du_lieu_sai_duoi_tep(tmp_path: Path, ten_tep: str) -> None:
    tep = tmp_path / ten_tep
    tep.write_text("noi dung bat ky", encoding="utf-8")
    with pytest.raises(LoiNapDuLieuError):
        nap_du_lieu(tep)


def test_trinh_nap_thieu_tep(tmp_path: Path) -> None:
    with pytest.raises(LoiNapDuLieuError):
        TrinhNapCSV(tmp_path / "a.csv").nap()
    with pytest.raises(LoiNapDuLieuError):
        TrinhNapOpenAQ(tmp_path / "b.json").nap()
    with pytest.raises(LoiNapDuLieuError):
        TrinhNapThoiTiet(tmp_path / "c.json").nap()


def test_cau_hinh_du_an_doc_hop_le() -> None:
    tep_cau_hinh = THU_MUC_GOC / "cau_hinh.yaml"
    ch = CauHinhDuAn(tep_cau_hinh)
    ch_classmethod = CauHinhDuAn.tu_tep_yaml(tep_cau_hinh)

    assert ch == ch_classmethod
    assert ch.thu_muc_raw == Path("data/raw")
    assert ch.cac_nam == [2022, 2023]
    assert ch.seed == 42
    assert ch.nguong_pm25_an_toan == 35.0
    assert ch.nguong_gio_lang < ch.nguong_gio_manh


@pytest.mark.parametrize("muc_thieu", ["duong_dan", "lam_sach", "seed"])
def test_cau_hinh_du_an_thieu_muc_bat_buoc(
    tmp_path: Path, muc_thieu: str
) -> None:
    du_lieu = _tao_cau_hinh_hop_le()
    du_lieu.pop(muc_thieu)
    tep = tmp_path / "thieu_muc.yaml"
    tep.write_text(yaml.safe_dump(du_lieu), encoding="utf-8")

    with pytest.raises(LoiCauHinhError):
        CauHinhDuAn(tep)


@pytest.mark.parametrize(
    "cap_nhat",
    [
        {"nguong_pm25_an_toan": 0.0},
        {"nguong_pm25_an_toan": -10.0},
        {"nguong_gio_lang": 15.0, "nguong_gio_manh": 15.0},
        {"nguong_gio_lang": 20.0, "nguong_gio_manh": 10.0},
        {"nguong_gio_lang": -1.0},
    ],
)
def test_cau_hinh_du_an_nguong_sai(
    tmp_path: Path, cap_nhat: dict[str, float]
) -> None:
    du_lieu = _tao_cau_hinh_hop_le()
    lam_sach = dict(du_lieu["lam_sach"])  # type: ignore[arg-type]
    lam_sach.update(cap_nhat)
    du_lieu["lam_sach"] = lam_sach
    tep = tmp_path / "nguong_sai.yaml"
    tep.write_text(yaml.safe_dump(du_lieu), encoding="utf-8")

    with pytest.raises(LoiCauHinhError):
        CauHinhDuAn(tep)


@pytest.mark.parametrize(
    "duong_dan_sai",
    ["C:/du_lieu/raw", "/tmp/du_lieu/raw"],
)
def test_cau_hinh_du_an_duong_dan_tuyet_doi(
    tmp_path: Path, duong_dan_sai: str
) -> None:
    du_lieu = _tao_cau_hinh_hop_le()
    duong_dan = dict(du_lieu["duong_dan"])  # type: ignore[arg-type]
    duong_dan["raw"] = duong_dan_sai
    du_lieu["duong_dan"] = duong_dan
    tep = tmp_path / "duong_dan_tuyet_doi.yaml"
    tep.write_text(yaml.safe_dump(du_lieu), encoding="utf-8")

    with pytest.raises(LoiCauHinhError):
        CauHinhDuAn(tep)
