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

    def tong_hop(self, theo: list[str]) -> pd.DataFrame:
        """Tong hop so gio, PM2.5 va ty le vuot nguong theo cac cot duoc chi dinh.

        Tham so:
            theo: danh sach ten cot dung de nhom, co the gom ca cot 'dieu_kien'.

        Tra ve:
            Bang moi, moi dong la mot nhom, gom cac cot so_gio, pm25_trung_binh,
            pm25_trung_vi, pm25_do_lech_chuan, so_gio_vuot, ty_le_vuot_pct.

        Ngoai le:
            ThieuCotError: khi theo rong hoac co ten cot khong ton tai trong bang.
        """
        if not theo:
            raise ThieuCotError("Danh sach cot 'theo' khong duoc rong.")
        cot_thieu = [cot for cot in theo if cot not in self._df.columns]
        if cot_thieu:
            raise ThieuCotError(f"Khong the tong hop theo cot khong ton tai: {cot_thieu}")

        bang = self._df.assign(vuot=self._df["vuot_nguong"].eq(True))
        ket_qua = (
            bang.groupby(theo, observed=True)
            .agg(
                so_gio=("pm25", "size"),
                pm25_trung_binh=("pm25", "mean"),
                pm25_trung_vi=("pm25", "median"),
                pm25_do_lech_chuan=("pm25", "std"),
                so_gio_vuot=("vuot", "sum"),
            )
            .reset_index()
        )
        ket_qua["ty_le_vuot_pct"] = ket_qua["so_gio_vuot"] / ket_qua["so_gio"] * 100
        return ket_qua.round(2)

    @staticmethod
    def _ty_le_pct(cot_bool: pd.Series) -> float:
        """Tinh ty le phan tram so gia tri True trong mot cot logic."""
        return float(cot_bool.eq(True).mean() * 100)

    def ty_le_vuot_theo_dieu_kien(self, theo_mua: bool = False) -> pd.DataFrame:
        """Tinh ty le phan tram gio vuot nguong cua tung nhom dieu kien thoi tiet.

        Tham so:
            theo_mua: True de tach rieng tung mua trong nam.

        Tra ve:
            Bang co chi muc la thanh_pho (va mua_trong_nam neu theo_mua), moi cot
            la mot nhom dieu kien; o khong co gio nao mang gia tri NaN.
        """
        cot_nhom = ["thanh_pho", "mua_trong_nam"] if theo_mua else ["thanh_pho"]
        bang = (
            self._df.groupby(cot_nhom + ["dieu_kien"])["vuot_nguong"]
            .agg(self._ty_le_pct)
            .unstack("dieu_kien")
        )
        return bang.reindex(columns=list(self.THU_TU_DIEU_KIEN))

    def he_so_chenh_lech(self, theo_mua: bool = False) -> pd.Series:
        """Tinh so lan ty le vuot nguong gio bat loi cao hon gio thuan loi.

        Tham so:
            theo_mua: True de tinh rieng cho tung mua trong nam.

        Tra ve:
            Series he so (lan); NaN khi thieu mot trong hai nhom hoac khi
            ty le cua nhom thuan loi bang 0 (khong chia duoc).
        """
        ty_le = self.ty_le_vuot_theo_dieu_kien(theo_mua=theo_mua)
        mau_so = ty_le[self.THUAN_LOI].where(ty_le[self.THUAN_LOI] > 0)
        return ty_le[self.BAT_LOI] / mau_so

    def pm25_trung_binh_theo_thang(self) -> pd.DataFrame:
        """Tinh nong do PM2.5 trung binh theo tung thang cua tung thanh pho.

        Tra ve:
            Bang co chi muc la dau moi thang, moi cot la mot thanh pho.
        """
        thang = self._df["thoi_diem"].dt.to_period("M").dt.to_timestamp()
        return (
            self._df.assign(thang=thang)
            .groupby(["thang", "thanh_pho"])["pm25"]
            .mean()
            .unstack("thanh_pho")
        )

    @staticmethod
    def _so_hoac_none(gia_tri: float) -> float | None:
        """Lam tron 2 chu so; tra None khi gia tri thieu de ghi JSON hop le."""
        return None if pd.isna(gia_tri) else round(float(gia_tri), 2)

    def tra_loi_cau_hoi(self) -> dict[str, object]:
        """Tra loi cau hoi phan tich bang cac con so cu the cho tung thanh pho.

        Tra ve:
            Tu dien phang, moi khoa la mot con so hoac mot chuoi:
            ty le vuot nguong (%) cua gio bat loi va thuan loi, he so chenh lech
            (lan) chung va theo tung mua, thanh pho co he so lon nhat.
            Gia tri None khi khong du du lieu de tinh.
        """
        ty_le = self.ty_le_vuot_theo_dieu_kien()
        he_so = self.he_so_chenh_lech()
        he_so_mua = self.he_so_chenh_lech(theo_mua=True)

        ket_qua: dict[str, object] = {"so_gio_phan_tich": len(self)}
        for tp in self.cac_thanh_pho:
            khoa_tp = self.chuyen_thanh_khoa(tp)
            ket_qua[f"ty_le_vuot_bat_loi_{khoa_tp}_pct"] = self._so_hoac_none(
                ty_le.loc[tp, self.BAT_LOI]
            )
            ket_qua[f"ty_le_vuot_thuan_loi_{khoa_tp}_pct"] = self._so_hoac_none(
                ty_le.loc[tp, self.THUAN_LOI]
            )
            ket_qua[f"he_so_chenh_{khoa_tp}"] = self._so_hoac_none(he_so.loc[tp])
            for mua in self.cac_mua:
                gia_tri = he_so_mua.get((tp, mua), float("nan"))
                khoa = f"he_so_chenh_{khoa_tp}_{self.chuyen_thanh_khoa(mua)}"
                ket_qua[khoa] = self._so_hoac_none(gia_tri)

        he_so_hop_le = he_so.dropna()
        ket_qua["thanh_pho_chenh_lech_lon_nhat"] = (
            str(he_so_hop_le.idxmax()) if not he_so_hop_le.empty else None
        )
        return ket_qua


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tong hop so lieu theo cac cot duoc chi dinh.

    Tham so:
        df: bang du lieu da lam sach.
        theo: danh sach ten cot dung de nhom.

    Tra ve:
        Bang moi, moi dong la mot nhom, kem cac cot thong ke mo ta.

    Ngoai le:
        ThieuCotError: khi df thieu cot bat buoc hoac mot ten cot trong `theo`
            khong co trong df.
        BangRongError: khi df khong co dong nao.
        CotToanGiaTriThieuError: khi mot cot bat buoc chi chua gia tri thieu.
    """
    return PhanTichBuiMin(df).tong_hop(theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tinh cac con so tra loi cau hoi phan tich cua nhom.

    Tham so:
        df: bang du lieu da lam sach.

    Tra ve:
        Tu dien tu ba khoa tro len, moi khoa la mot con so hoac mot chuoi.

    Ngoai le:
        ThieuCotError: khi df thieu cot bat buoc.
        BangRongError: khi df khong co dong nao.
        CotToanGiaTriThieuError: khi mot cot bat buoc chi chua gia tri thieu.
    """
    return PhanTichBuiMin(df).tra_loi_cau_hoi()