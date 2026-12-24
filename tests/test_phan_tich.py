import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from bui_min_thoi_tiet.lop_co_so import ThieuCotError
from bui_min_thoi_tiet.phan_tich import (
    BangRongError,
    CotToanGiaTriThieuError,
    PhanTichBuiMin,
    tong_hop,
    tra_loi_cau_hoi,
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


def test_tong_hop_theo_thanh_pho(bang_mau: pd.DataFrame) -> None:
    ket_qua = PhanTichBuiMin(bang_mau).tong_hop(["thanh_pho"]).set_index("thanh_pho")
    # Ha Noi: 8 gio 55 + 8 gio 20 -> TB 37.5, vuot 8/16. TP.HCM: 4 gio 55 + 12 gio 20.
    assert ket_qua.loc["Ha Noi", "so_gio"] == 16
    assert ket_qua.loc["Ha Noi", "pm25_trung_binh"] == 37.5
    assert ket_qua.loc["Ha Noi", "ty_le_vuot_pct"] == 50.0
    assert ket_qua.loc["TP.HCM", "pm25_trung_binh"] == 28.75
    assert ket_qua.loc["TP.HCM", "ty_le_vuot_pct"] == 25.0


def test_tong_hop_nhieu_cot_giu_tong_so_gio(bang_mau: pd.DataFrame) -> None:
    ket_qua = PhanTichBuiMin(bang_mau).tong_hop(["thanh_pho", "mua_trong_nam"])
    assert len(ket_qua) == 4
    assert ket_qua["so_gio"].sum() == len(bang_mau)


def test_tong_hop_theo_cot_dieu_kien(bang_mau: pd.DataFrame) -> None:
    ket_qua = PhanTichBuiMin(bang_mau).tong_hop(["dieu_kien"]).set_index("dieu_kien")
    assert ket_qua.loc["Bat loi", "so_gio"] == 14
    assert ket_qua["so_gio"].sum() == len(bang_mau)


def test_tong_hop_thieu_cot_theo(bang_mau: pd.DataFrame) -> None:
    with pytest.raises(ThieuCotError):
        PhanTichBuiMin(bang_mau).tong_hop(["cot_khong_ton_tai"])


def test_tong_hop_ham_cong_khai_khop_voi_lop(bang_mau: pd.DataFrame) -> None:
    pd.testing.assert_frame_equal(
        tong_hop(bang_mau, ["thanh_pho"]),
        PhanTichBuiMin(bang_mau).tong_hop(["thanh_pho"]),
    )


def test_tong_hop_bang_rong(bang_mau: pd.DataFrame) -> None:
    with pytest.raises(BangRongError):
        tong_hop(bang_mau.iloc[0:0], ["thanh_pho"])


def test_tra_loi_cau_hoi_dung_so_tinh_tay(bang_mau: pd.DataFrame) -> None:
    ket_qua = tra_loi_cau_hoi(bang_mau)
    # Ha Noi: bat loi 5/8 = 62.5 %, thuan loi 2/6 = 33.33 %, he so 1.875.
    assert ket_qua["ty_le_vuot_bat_loi_ha_noi_pct"] == 62.5
    assert ket_qua["ty_le_vuot_thuan_loi_ha_noi_pct"] == 33.33
    assert ket_qua["he_so_chenh_ha_noi"] == 1.88
    # Theo mua: Ha Noi kho 75/50, mua 50/25; TP.HCM kho 50/25, mua 25/25.
    assert ket_qua["he_so_chenh_ha_noi_mua_kho"] == 1.5
    assert ket_qua["he_so_chenh_ha_noi_mua_mua"] == 2.0
    assert ket_qua["he_so_chenh_tp_hcm_mua_kho"] == 2.0
    assert ket_qua["he_so_chenh_tp_hcm_mua_mua"] == 1.0
    assert ket_qua["thanh_pho_chenh_lech_lon_nhat"] == "Ha Noi"


def test_tra_loi_cau_hoi_ghi_duoc_json(bang_mau: pd.DataFrame) -> None:
    ket_qua = tra_loi_cau_hoi(bang_mau)
    assert len(ket_qua) >= 3
    json.dumps(ket_qua, allow_nan=False)


def test_tra_loi_cau_hoi_khong_co_gio_thuan_loi_vuot(bang_mau: pd.DataFrame) -> None:
    bang = bang_mau.copy()
    thuan_loi = bang["co_mua"] | bang["muc_gio"].eq("Gio manh")
    bang.loc[thuan_loi, "vuot_nguong"] = False
    ket_qua = tra_loi_cau_hoi(bang)
    # Ty le gio thuan loi bang 0 -> khong chia duoc -> None thay vi vo cung.
    assert ket_qua["he_so_chenh_ha_noi"] is None
    assert ket_qua["thanh_pho_chenh_lech_lon_nhat"] is None


def test_tra_loi_cau_hoi_cot_toan_gia_tri_thieu(bang_mau: pd.DataFrame) -> None:
    bang = bang_mau.copy()
    bang["vuot_nguong"] = np.nan
    with pytest.raises(CotToanGiaTriThieuError):
        tra_loi_cau_hoi(bang)


def test_tra_loi_cau_hoi_bang_rong(bang_mau: pd.DataFrame) -> None:
    with pytest.raises(BangRongError):
        tra_loi_cau_hoi(bang_mau.iloc[0:0])