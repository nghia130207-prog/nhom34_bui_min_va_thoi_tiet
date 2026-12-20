from pathlib import Path
import json

import pandas as pd
import pytest

from bui_min_thoi_tiet import nap_du_lieu
from bui_min_thoi_tiet.lop_co_so import LoiNapDuLieuError
from bui_min_thoi_tiet.nap import (
    TrinhNapCSV,
    TrinhNapOpenAQ,
    TrinhNapThoiTiet,
)

THU_MUC_MAU = Path(__file__).parent / "du_lieu_mau"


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


def test_trinh_nap_csv_va_gan_cot_bo_sung() -> None:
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
                {"hourly": {"time": ["2022-01-01T00:00", "2022-01-01T01:00"], "wind_speed_10m": [3.2]}}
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


def test_cac_trinh_nap_thieu_tep(tmp_path: Path) -> None:
    with pytest.raises(LoiNapDuLieuError):
        TrinhNapCSV(tmp_path / "a.csv").nap()
    with pytest.raises(LoiNapDuLieuError):
        TrinhNapOpenAQ(tmp_path / "b.json").nap()
    with pytest.raises(LoiNapDuLieuError):
        TrinhNapThoiTiet(tmp_path / "c.json").nap()

