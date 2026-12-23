from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from bui_min_thoi_tiet.lop_co_so import ThieuCotError
from bui_min_thoi_tiet.phan_tich import (
    BangRongError,
    CotToanGiaTriThieuError,
    PhanTichBuiMin,
)

TEP_MAU = Path(__file__).parent / "du_lieu_mau" / "bang_sach_mau.csv"


@pytest.fixture
def bang_mau() -> pd.DataFrame:
    """Bang sach 32 dong: moi thanh pho 16 gio, chia cho Mua kho va Mua mua."""
    return pd.read_csv(TEP_MAU, parse_dates=["thoi_diem"])


def test_phan_tich_bui_min_len_va_repr(bang_mau: pd.DataFrame) -> None:
    phan_tich = PhanTichBuiMin(bang_mau)
    assert len(phan_tich) == 32
    assert "so_dong=32" in repr(phan_tich)
    assert phan_tich.cac_thanh_pho == ["Ha Noi", "TP.HCM"]
    assert PhanTichBuiMin.chuyen_thanh_khoa("TP.HCM") == "tp_hcm"


def test_phan_tich_bui_min_phan_loai_dieu_kien(bang_mau: pd.DataFrame) -> None:
    dem = PhanTichBuiMin(bang_mau).bang["dieu_kien"].value_counts()
    # Bat loi: Ha Noi 8 + TP.HCM 6; Thuan loi: 6 + 8; Trung gian: 4 gio gio vua khong mua.
    assert dem["Bat loi"] == 14
    assert dem["Thuan loi"] == 14
    assert dem["Trung gian"] == 4


def test_phan_tich_bui_min_khong_sua_df_goc(bang_mau: pd.DataFrame) -> None:
    ban_goc = bang_mau.copy()
    PhanTichBuiMin(bang_mau)
    pd.testing.assert_frame_equal(bang_mau, ban_goc)


def test_phan_tich_bui_min_thieu_cot(bang_mau: pd.DataFrame) -> None:
    with pytest.raises(ThieuCotError):
        PhanTichBuiMin(bang_mau.drop(columns=["pm25"]))


def test_phan_tich_bui_min_bang_rong(bang_mau: pd.DataFrame) -> None:
    with pytest.raises(BangRongError):
        PhanTichBuiMin(bang_mau.iloc[0:0])


def test_phan_tich_bui_min_cot_toan_gia_tri_thieu(bang_mau: pd.DataFrame) -> None:
    bang = bang_mau.copy()
    bang["pm25"] = np.nan
    with pytest.raises(CotToanGiaTriThieuError):
        PhanTichBuiMin(bang)