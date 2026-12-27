"""Kiem thu don vi cho mo-dun bui_min_thoi_tiet.lam_sach."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

_THU_MUC_SRC = Path(__file__).resolve().parent.parent / "src"
if str(_THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(_THU_MUC_SRC))

from bui_min_thoi_tiet.lam_sach import (
    BoLamSach,
    COT_DAU_RA,
    LoiLamSachError,
    ghep_nguon,
    lam_sach,
    thong_ke_lam_sach,
)
from bui_min_thoi_tiet.lop_co_so import ThieuCotError
from bui_min_thoi_tiet.nap import TrinhNapCSV, TrinhNapOpenAQ, TrinhNapThoiTiet

THU_MUC_MAU = Path(__file__).parent / "du_lieu_mau"


def _tao_bang_nen(ban_ghi: list[dict[str, object]]) -> pd.DataFrame:
    """Tao DataFrame mau theo luoc do 6 cot nen cua lam_sach."""
    cot = [
        "thoi_diem",
        "thanh_pho",
        "cam_bien_id",
        "pm25",
        "toc_do_gio_kmh",
        "luong_mua_mm",
    ]
    if not ban_ghi:
        return pd.DataFrame(columns=cot)
    return pd.DataFrame(ban_ghi, columns=cot)


def test_ghep_nguon_tu_du_lieu_mau() -> None:
    """Kiem tra ghep 3 bang mau khong mat dong va khop du thoi tiet."""
    df_tram = TrinhNapCSV(THU_MUC_MAU / "danh_sach_tram_mau.csv").nap()
    df_pm25 = TrinhNapOpenAQ(
        THU_MUC_MAU / "pm25_hanoi_mau.json", cam_bien_id=21632
    ).nap()
    df_thoi_tiet = TrinhNapThoiTiet(
        THU_MUC_MAU / "thoi_tiet_ha_noi_mau.json", thanh_pho="Ha Noi"
    ).nap()

    df_ghep = ghep_nguon(df_pm25, df_tram, df_thoi_tiet)
    assert len(df_ghep) == 8
    assert df_ghep["wind_speed_10m"].notna().all()
    assert df_ghep["ten_tram"].eq("Hanoi").all()


def test_ghep_nguon_trung_khoa_tram_nem_loi() -> None:
    """Kiem tra ghep_nguon nem LoiLamSachError khi bang tram trung khoa."""
    df_tram = TrinhNapCSV(THU_MUC_MAU / "danh_sach_tram_mau.csv").nap()
    df_tram_trung = pd.concat([df_tram, df_tram.iloc[[0]]], ignore_index=True)
    df_pm25 = TrinhNapOpenAQ(
        THU_MUC_MAU / "pm25_hanoi_mau.json", cam_bien_id=21632
    ).nap()
    df_thoi_tiet = TrinhNapThoiTiet(
        THU_MUC_MAU / "thoi_tiet_ha_noi_mau.json", thanh_pho="Ha Noi"
    ).nap()

    with pytest.raises(LoiLamSachError):
        ghep_nguon(df_pm25, df_tram_trung, df_thoi_tiet)


def test_lam_sach_cau_truc_va_kieu_du_lieu() -> None:
    """Kiem tra dau ra lam_sach co dung 10 cot, dung kieu va repr hop le."""
    df_tram = TrinhNapCSV(THU_MUC_MAU / "danh_sach_tram_mau.csv").nap()
    df_pm25 = TrinhNapOpenAQ(
        THU_MUC_MAU / "pm25_hanoi_mau.json", cam_bien_id=21632
    ).nap()
    df_thoi_tiet = TrinhNapThoiTiet(
        THU_MUC_MAU / "thoi_tiet_ha_noi_mau.json", thanh_pho="Ha Noi"
    ).nap()
    df_ghep = ghep_nguon(df_pm25, df_tram, df_thoi_tiet)

    assert repr(BoLamSach()) == "BoLamSach()"
    df_sach = lam_sach(df_ghep)
    assert tuple(df_sach.columns) == COT_DAU_RA
    assert len(df_sach) == 8
    assert pd.api.types.is_datetime64_any_dtype(df_sach["thoi_diem"])
    assert pd.api.types.is_integer_dtype(df_sach["cam_bien_id"])
    assert pd.api.types.is_float_dtype(df_sach["pm25"])
    assert pd.api.types.is_float_dtype(df_sach["toc_do_gio_kmh"])
    assert pd.api.types.is_float_dtype(df_sach["luong_mua_mm"])
    assert pd.api.types.is_bool_dtype(df_sach["co_mua"])
    assert pd.api.types.is_bool_dtype(df_sach["vuot_nguong"])


def test_lam_sach_khong_sua_bang_goc_va_luy_dang() -> None:
    """Kiem tra lam_sach khong sua bang goc va cho cung ket qua khi chay lai."""
    df_goc = _tao_bang_nen(
        [
            {
                "thoi_diem": "2022-05-01T00:00:00+07:00",
                "thanh_pho": "Hanoi",
                "cam_bien_id": 21632,
                "pm25": 40.0,
                "toc_do_gio_kmh": 5.0,
                "luong_mua_mm": 0.0,
            },
            {
                "thoi_diem": "2022-05-01T01:00:00+07:00",
                "thanh_pho": "Hanoi",
                "cam_bien_id": 21632,
                "pm25": 985.0,
                "toc_do_gio_kmh": 8.0,
                "luong_mua_mm": 1.0,
            },
        ]
    )
    ban_sao = df_goc.copy(deep=True)

    df_lan_1 = lam_sach(df_goc)
    df_lan_2 = lam_sach(df_lan_1)

    pd.testing.assert_frame_equal(df_goc, ban_sao)
    pd.testing.assert_frame_equal(df_lan_1, df_lan_2)


def test_lam_sach_bang_rong() -> None:
    """Kiem tra bang dau vao rong van tra ve bang rong dung 10 cot."""
    df_rong = _tao_bang_nen([])
    df_sach = lam_sach(df_rong)
    assert df_sach.shape == (0, 10)
    assert tuple(df_sach.columns) == COT_DAU_RA


def test_lam_sach_thieu_cot_nem_loi() -> None:
    """Kiem tra bang thieu cot bat buoc nem ngoai le ThieuCotError."""
    df_thieu = pd.DataFrame(
        {"thoi_diem": ["2022-01-01T00:00"], "thanh_pho": ["Ha Noi"]}
    )
    with pytest.raises(ThieuCotError):
        lam_sach(df_thieu)


def test_lam_sach_cot_toan_nan_nem_loi() -> None:
    """Kiem tra cot bat buoc toan NaN nem ngoai le LoiLamSachError."""
    df_nan = _tao_bang_nen(
        [
            {
                "thoi_diem": "2022-01-01T00:00:00+07:00",
                "thanh_pho": "Ha Noi",
                "cam_bien_id": 21632,
                "pm25": np.nan,
                "toc_do_gio_kmh": 5.0,
                "luong_mua_mm": 0.0,
            }
        ]
    )
    with pytest.raises(LoiLamSachError):
        lam_sach(df_nan)


def test_lam_sach_loai_ma_loi_giu_gia_tri_khong() -> None:
    """Kiem tra loai ma loi 985.0, so am, NaN nhung giu nguyen pm25 == 0.0."""
    df = _tao_bang_nen(
        [
            {
                "thoi_diem": "2022-01-01T00:00:00+07:00",
                "thanh_pho": "TP.HCM",
                "cam_bien_id": 21631,
                "pm25": 0.0,
                "toc_do_gio_kmh": 4.0,
                "luong_mua_mm": 0.0,
            },
            {
                "thoi_diem": "2022-01-01T01:00:00+07:00",
                "thanh_pho": "TP.HCM",
                "cam_bien_id": 21631,
                "pm25": 985.0,
                "toc_do_gio_kmh": 4.0,
                "luong_mua_mm": 0.0,
            },
            {
                "thoi_diem": "2022-01-01T02:00:00+07:00",
                "thanh_pho": "TP.HCM",
                "cam_bien_id": 21631,
                "pm25": -2.5,
                "toc_do_gio_kmh": 4.0,
                "luong_mua_mm": 0.0,
            },
            {
                "thoi_diem": "2022-01-01T03:00:00+07:00",
                "thanh_pho": "TP.HCM",
                "cam_bien_id": 21631,
                "pm25": np.nan,
                "toc_do_gio_kmh": 4.0,
                "luong_mua_mm": 0.0,
            },
        ]
    )
    df_sach = lam_sach(df)
    assert len(df_sach) == 1
    assert df_sach["pm25"].iloc[0] == 0.0


def test_lam_sach_khu_trung_theo_khoa() -> None:
    """Kiem tra khu dong trung khoa (cam_bien_id, thoi_diem) giu ban ghi dau."""
    df = _tao_bang_nen(
        [
            {
                "thoi_diem": "2022-06-01T08:00:00+07:00",
                "thanh_pho": "Ha Noi",
                "cam_bien_id": 21632,
                "pm25": 20.0,
                "toc_do_gio_kmh": 5.0,
                "luong_mua_mm": 0.0,
            },
            {
                "thoi_diem": "2022-06-01T08:00:00+07:00",
                "thanh_pho": "Ha Noi",
                "cam_bien_id": 21632,
                "pm25": 55.0,
                "toc_do_gio_kmh": 5.0,
                "luong_mua_mm": 0.0,
            },
        ]
    )
    df_sach = lam_sach(df)
    assert len(df_sach) == 1
    assert df_sach["pm25"].iloc[0] == 20.0


def test_lam_sach_bien_nguong_gio_mua_pm25_va_mua_nam() -> None:
    """Kiem tra gia tri bien cua 4 cot dan xuat muc_gio, co_mua, vuot_nguong, mua."""
    df = _tao_bang_nen(
        [
            {
                "thoi_diem": "2022-04-30T23:00:00+07:00",
                "thanh_pho": "Ha Noi",
                "cam_bien_id": 21632,
                "pm25": 35.0,
                "toc_do_gio_kmh": 5.9,
                "luong_mua_mm": 0.0,
            },
            {
                "thoi_diem": "2022-05-01T00:00:00+07:00",
                "thanh_pho": "Ha Noi",
                "cam_bien_id": 21632,
                "pm25": 35.1,
                "toc_do_gio_kmh": 6.0,
                "luong_mua_mm": 0.1,
            },
            {
                "thoi_diem": "2022-10-31T23:00:00+07:00",
                "thanh_pho": "TP.HCM",
                "cam_bien_id": 21631,
                "pm25": 10.0,
                "toc_do_gio_kmh": 14.9,
                "luong_mua_mm": 0.0,
            },
            {
                "thoi_diem": "2022-11-01T00:00:00+07:00",
                "thanh_pho": "TP.HCM",
                "cam_bien_id": 21631,
                "pm25": 10.0,
                "toc_do_gio_kmh": 15.0,
                "luong_mua_mm": 2.0,
            },
        ]
    )
    df_sach = lam_sach(df).sort_values("thoi_diem").reset_index(drop=True)
    assert df_sach["vuot_nguong"].tolist() == [False, True, False, False]
    assert df_sach["muc_gio"].tolist() == [
        "Lang gio",
        "Gio vua",
        "Gio vua",
        "Gio manh",
    ]
    assert df_sach["co_mua"].tolist() == [False, True, False, True]
    assert df_sach["mua_trong_nam"].tolist() == [
        "Mua kho",
        "Mua mua",
        "Mua mua",
        "Mua kho",
    ]


def test_thong_ke_lam_sach_khop_tinh_tay_va_kieu_int() -> None:
    """Kiem tra thong_ke_lam_sach khop so dem tay va tra ve dung kieu int."""
    df_ban = _tao_bang_nen(
        [
            {
                "thoi_diem": "2022-01-01T00:00:00+07:00",
                "thanh_pho": "Hanoi",
                "cam_bien_id": 21632,
                "pm25": 25.0,
                "toc_do_gio_kmh": 5.0,
                "luong_mua_mm": 0.0,
            },
            {
                "thoi_diem": "2022-01-01T00:00:00+07:00",
                "thanh_pho": "Hanoi",
                "cam_bien_id": 21632,
                "pm25": 25.0,
                "toc_do_gio_kmh": 5.0,
                "luong_mua_mm": 0.0,
            },
            {
                "thoi_diem": "2022-01-01T01:00:00+07:00",
                "thanh_pho": "Hanoi",
                "cam_bien_id": 21632,
                "pm25": np.nan,
                "toc_do_gio_kmh": 6.0,
                "luong_mua_mm": 0.0,
            },
            {
                "thoi_diem": "2022-01-01T02:00:00+07:00",
                "thanh_pho": "Hanoi",
                "cam_bien_id": 21632,
                "pm25": 985.0,
                "toc_do_gio_kmh": 6.0,
                "luong_mua_mm": 0.0,
            },
            {
                "thoi_diem": "2022-01-01T03:00:00+07:00",
                "thanh_pho": "US Diplomatic Post: Ho Chi Minh City",
                "cam_bien_id": 21631,
                "pm25": "loi_so",
                "toc_do_gio_kmh": 8.0,
                "luong_mua_mm": 0.5,
            },
        ]
    )
    df_sach = lam_sach(df_ban)
    tk = thong_ke_lam_sach(df_ban, df_sach)

    assert set(tk.keys()) == {
        "gia_tri_thieu",
        "ban_ghi_trung",
        "kieu_sai",
        "danh_muc_chuan_hoa",
    }
    assert all(type(v) is int for v in tk.values())
    assert tk == {
        "gia_tri_thieu": 2,
        "ban_ghi_trung": 1,
        "kieu_sai": 1,
        "danh_muc_chuan_hoa": 5,
    }


def test_thong_ke_lam_sach_bang_da_sach_bang_khong() -> None:
    """Kiem tra bang da sach cho ca 4 chi so thong ke bang 0."""
    df = _tao_bang_nen(
        [
            {
                "thoi_diem": "2022-05-01T00:00:00+07:00",
                "thanh_pho": "Ha Noi",
                "cam_bien_id": 21632,
                "pm25": 30.0,
                "toc_do_gio_kmh": 7.0,
                "luong_mua_mm": 0.0,
            }
        ]
    )
    df_sach = lam_sach(df)
    tk = thong_ke_lam_sach(df_sach, df_sach)
    assert tk == {
        "gia_tri_thieu": 0,
        "ban_ghi_trung": 0,
        "kieu_sai": 0,
        "danh_muc_chuan_hoa": 0,
    }