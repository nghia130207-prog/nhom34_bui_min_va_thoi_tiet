import re
import unicodedata

import pandas as pd

from .lop_co_so import LoiDuAnError, ThieuCotError


class BangRongError(LoiDuAnError):
    """Ngoai le xay ra khi bang du lieu dua vao phan tich khong co dong nao."""


class CotToanGiaTriThieuError(LoiDuAnError):
    """Ngoai le xay ra khi mot cot bat buoc chi chua toan gia tri thieu."""


class PhanTichBuiMin:
    """Tinh cac chi so mo ta tra loi cau hoi phan tich tu bang du lieu da lam sach."""

    COT_BAT_BUOC = (
        "thoi_diem",
        "thanh_pho",
        "pm25",
        "muc_gio",
        "co_mua",
        "vuot_nguong",
        "mua_trong_nam",
    )
    # Nhan muc gio do lam_sach.py sinh ra (giao keo ten cot cua nhom).
    NHAN_LANG_GIO = "Lang gio"
    NHAN_GIO_MANH = "Gio manh"
    # Ba nhom dieu kien thoi tiet, xep theo thu tu tu bat loi den thuan loi.
    BAT_LOI = "Bat loi"
    TRUNG_GIAN = "Trung gian"
    THUAN_LOI = "Thuan loi"
    THU_TU_DIEU_KIEN = (BAT_LOI, TRUNG_GIAN, THUAN_LOI)

    def __init__(self, df: pd.DataFrame) -> None:
        """Kiem tra bang dau vao va tao ban sao co them cot dieu_kien.

        Tham so:
            df: bang du lieu da lam sach theo giao keo 10 cot cua nhom.

        Tra ve:
            Khong co.

        Ngoai le:
            ThieuCotError: khi df thieu mot cot trong COT_BAT_BUOC.
            BangRongError: khi df khong co dong nao.
            CotToanGiaTriThieuError: khi mot cot bat buoc chi chua gia tri thieu.
        """
        self.kiem_tra_bang(df, self.COT_BAT_BUOC)
        self._df = df.copy()
        self._df["thoi_diem"] = pd.to_datetime(self._df["thoi_diem"])
        self._df["dieu_kien"] = self._phan_loai_dieu_kien()

    @staticmethod
    def kiem_tra_bang(df: pd.DataFrame, cot_bat_buoc: tuple[str, ...] | list[str]) -> None:
        """Kiem tra bang co du cot, khong rong va khong co cot toan gia tri thieu.

        Tham so:
            df: bang can kiem tra.
            cot_bat_buoc: danh sach ten cot phai co trong df.

        Tra ve:
            Khong co.

        Ngoai le:
            ThieuCotError: khi df thieu it nhat mot cot bat buoc.
            BangRongError: khi df khong co dong nao.
            CotToanGiaTriThieuError: khi mot cot bat buoc chi chua gia tri thieu.
        """
        cot_thieu = [cot for cot in cot_bat_buoc if cot not in df.columns]
        if cot_thieu:
            raise ThieuCotError(f"Bang du lieu thieu cot bat buoc: {cot_thieu}")
        if df.empty:
            raise BangRongError("Bang du lieu khong co dong nao de phan tich.")
        for cot in cot_bat_buoc:
            if df[cot].isna().all():
                raise CotToanGiaTriThieuError(f"Cot '{cot}' chi chua gia tri thieu.")

    @staticmethod
    def chuyen_thanh_khoa(ten: str) -> str:
        """Chuyen mot nhan bat ky thanh ten khoa chu thuong khong dau.

        Tham so:
            ten: nhan goc, vi du 'TP.HCM' hoac 'Mua kho'.

        Tra ve:
            Chuoi chi gom chu thuong, chu so va dau gach duoi, vi du 'tp_hcm'.
        """
        khong_dau = unicodedata.normalize("NFKD", ten).encode("ascii", "ignore").decode()
        return re.sub(r"[^a-z0-9]+", "_", khong_dau.lower()).strip("_")

    def _phan_loai_dieu_kien(self) -> pd.Series:
        """Gan moi gio vao mot trong ba nhom dieu kien thoi tiet."""
        co_mua = self._df["co_mua"].eq(True)
        lang_gio = self._df["muc_gio"].eq(self.NHAN_LANG_GIO)
        gio_manh = self._df["muc_gio"].eq(self.NHAN_GIO_MANH)

        dieu_kien = pd.Series(self.TRUNG_GIAN, index=self._df.index)
        dieu_kien[lang_gio & ~co_mua] = self.BAT_LOI
        dieu_kien[gio_manh | co_mua] = self.THUAN_LOI
        return dieu_kien

    @property
    def bang(self) -> pd.DataFrame:
        """Tra ve ban sao bang du lieu noi bo (da co them cot dieu_kien).

        Tra ve:
            DataFrame ban sao, sua ban sao khong anh huong doi tuong.
        """
        return self._df.copy()

    @property
    def cac_thanh_pho(self) -> list[str]:
        """Tra ve danh sach thanh pho co trong du lieu, sap xep theo ten.

        Tra ve:
            Danh sach ten thanh pho khong trung lap.
        """
        return sorted(self._df["thanh_pho"].dropna().unique().tolist())

    @property
    def cac_mua(self) -> list[str]:
        """Tra ve danh sach cac mua co trong du lieu, sap xep theo ten.

        Tra ve:
            Danh sach nhan mua khong trung lap.
        """
        return sorted(self._df["mua_trong_nam"].dropna().unique().tolist())

    def __len__(self) -> int:
        """Tra ve so gio (so dong) dang duoc phan tich.

        Tra ve:
            So dong cua bang du lieu.
        """
        return len(self._df)

    def __repr__(self) -> str:
        """Tra ve chuoi mo ta ngan gon doi tuong, dung khi ghi nhat ky.

        Tra ve:
            Chuoi gom so dong va cac thanh pho.
        """
        return f"PhanTichBuiMin(so_dong={len(self)}, thanh_pho={self.cac_thanh_pho})"