from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from bui_min_thoi_tiet.bieu_do import VeBieuDo, ve_bieu_do
from bui_min_thoi_tiet.lop_co_so import ThieuCotError
from bui_min_thoi_tiet.phan_tich import BangRongError, CotToanGiaTriThieuError, PhanTichBuiMin

TEP_MAU = Path(__file__).parent / "du_lieu_mau" / "bang_sach_mau.csv"


@pytest.fixture
def bang_mau() -> pd.DataFrame:
    """Bang sach 32 dong dung chung cho cac kiem thu bieu do."""
    return pd.read_csv(TEP_MAU, parse_dates=["thoi_diem"])


def test_ve_ty_le_theo_dieu_kien_tao_png(bang_mau: pd.DataFrame, tmp_path: Path) -> None:
    tep = VeBieuDo(PhanTichBuiMin(bang_mau)).ve_ty_le_theo_dieu_kien(tmp_path)
    assert tep.is_file()
    assert tep.suffix == ".png"


def test_ve_ty_le_theo_dieu_kien_do_phan_giai(bang_mau: pd.DataFrame, tmp_path: Path) -> None:
    tep = VeBieuDo(PhanTichBuiMin(bang_mau), dpi=200).ve_ty_le_theo_dieu_kien(tmp_path)
    with Image.open(tep) as anh:
        dpi_x, _ = anh.info["dpi"]
    assert round(dpi_x) == 200


def test_ve_bieu_do_dpi_qua_thap(bang_mau: pd.DataFrame) -> None:
    with pytest.raises(ValueError):
        VeBieuDo(PhanTichBuiMin(bang_mau), dpi=100)


def test_ve_bieu_do_tao_du_tep_png(bang_mau: pd.DataFrame, tmp_path: Path) -> None:
    ds_tep = ve_bieu_do(bang_mau, tmp_path)
    assert len(ds_tep) == 3
    for tep in ds_tep:
        assert tep.is_file()
        assert tep.suffix == ".png"
        with Image.open(tep) as anh:
            assert round(anh.info["dpi"][0]) >= 150


def test_ve_bieu_do_chi_ghi_vao_thu_muc_ra(bang_mau: pd.DataFrame, tmp_path: Path) -> None:
    thu_muc_ra = tmp_path / "hinh" / "con"
    ve_bieu_do(bang_mau, str(thu_muc_ra))
    assert thu_muc_ra.is_dir()
    tep_ngoai = [p for p in tmp_path.rglob("*") if p.is_file() and p.parent != thu_muc_ra]
    assert tep_ngoai == []


def test_ve_bieu_do_bang_rong(bang_mau: pd.DataFrame, tmp_path: Path) -> None:
    with pytest.raises(BangRongError):
        ve_bieu_do(bang_mau.iloc[0:0], tmp_path)


def test_ve_bieu_do_thieu_cot(bang_mau: pd.DataFrame, tmp_path: Path) -> None:
    with pytest.raises(ThieuCotError):
        ve_bieu_do(bang_mau.drop(columns=["muc_gio"]), tmp_path)


def test_ve_bieu_do_cot_toan_gia_tri_thieu(bang_mau: pd.DataFrame, tmp_path: Path) -> None:
    bang = bang_mau.copy()
    bang["vuot_nguong"] = np.nan
    with pytest.raises(CotToanGiaTriThieuError):
        ve_bieu_do(bang, tmp_path)