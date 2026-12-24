"""Mo-dun ghep nguon va lam sach du lieu PM2.5 ket hop thoi tiet."""

from abc import ABC, abstractmethod
import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .cau_hinh import CauHinhDuAn
from .lop_co_so import LoiDuAnError, ThieuCotError

nhat_ky = logging.getLogger(__name__)

COT_DAU_RA: tuple[str, ...] = (
    "thoi_diem",
    "thanh_pho",
    "cam_bien_id",
    "pm25",
    "toc_do_gio_kmh",
    "luong_mua_mm",
    "muc_gio",
    "co_mua",
    "vuot_nguong",
    "mua_trong_nam",
)


class LoiLamSachError(LoiDuAnError):
    """Ngoai le xay ra khi du lieu vi pham quy tac ghep nguon hoac lam sach."""


def _tim_tep_cau_hinh() -> Path:
    """Tim duong dan toi tep cau_hinh.yaml tu thu muc hien tai hoac goc du an.

    Tham so:
        Khong co.

    Tra ve:
        Doi tuong Path tro toi tep cau_hinh.yaml.

    Ngoai le:
        Khong co.
    """
    tep_hien_tai = Path("cau_hinh.yaml")
    if tep_hien_tai.is_file():
        return tep_hien_tai
    return Path(__file__).resolve().parents[2] / "cau_hinh.yaml"


def _chuan_hoa_cau_hinh(
    cau_hinh: CauHinhDuAn | dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Chuyen cau hinh dau vao sang dang tu dien de cac lop xu ly dung chung.

    Tham so:
        cau_hinh: doi tuong CauHinhDuAn, tu dien cau hinh, hoac None de doc mac dinh.

    Tra ve:
        Tu dien chua toan bo tham so cau hinh cua du an.

    Ngoai le:
        LoiLamSachError: khi cau_hinh khong dung kieu ho tro.
    """
    if cau_hinh is None:
        return CauHinhDuAn(_tim_tep_cau_hinh()).thanh_dict()
    if isinstance(cau_hinh, CauHinhDuAn):
        return cau_hinh.thanh_dict()
    if isinstance(cau_hinh, dict):
        return cau_hinh
    raise LoiLamSachError("Tham so 'cau_hinh' phai la CauHinhDuAn, dict hoac None.")


class BoXuLyDuLieu(ABC):
    """Lop truu tuong cung cap ham kiem tra cot va cau hinh dung chung."""

    def __init__(self, cau_hinh: CauHinhDuAn | dict[str, Any] | None = None) -> None:
        """Khoi tao bo xu ly voi tham so cau hinh du an.

        Tham so:
            cau_hinh: doi tuong CauHinhDuAn, tu dien cau hinh, hoac None.

        Tra ve:
            Khong co.

        Ngoai le:
            LoiLamSachError: khi cau hinh truyen vao khong hop le.
        """
        self._cau_hinh = _chuan_hoa_cau_hinh(cau_hinh)

    @property
    def cau_hinh(self) -> dict[str, Any]:
        """Tra ve tu dien cau hinh dang duoc bo xu ly su dung.

        Tham so:
            Khong co.

        Tra ve:
            Tu dien chua tham so cau hinh.

        Ngoai le:
            Khong co.
        """
        return self._cau_hinh

    @staticmethod
    def kiem_tra_cot_bat_buoc(
        df: pd.DataFrame,
        cot_bat_buoc: tuple[str, ...],
        ten_bang: str,
    ) -> None:
        """Kiem tra DataFrame co du cac cot bat buoc hay khong.

        Tham so:
            df: bang DataFrame can kiem tra.
            cot_bat_buoc: bo ten cot bat buoc phai co trong bang.
            ten_bang: ten mo ta bang de ghi vao thong bao loi.

        Tra ve:
            Khong co.

        Ngoai le:
            ThieuCotError: khi bang thieu it nhat mot cot trong cot_bat_buoc.
        """
        cot_thieu = [cot for cot in cot_bat_buoc if cot not in df.columns]
        if cot_thieu:
            raise ThieuCotError(
                f"Bang '{ten_bang}' thieu cac cot bat buoc: {', '.join(cot_thieu)}"
            )

    @staticmethod
    def chuan_hoa_moc_thoi_gian(chuoi_gio: pd.Series) -> pd.Series:
        """Chuyen cot thoi gian ve datetime64[ns] gio Viet Nam khong mui gio.

        Tham so:
            chuoi_gio: Series chua chuoi hoac moc thoi gian can chuan hoa.

        Tra ve:
            Series kieu datetime64[ns] theo gio Asia/Ho_Chi_Minh, khong con mui gio.

        Ngoai le:
            Khong co.
        """
        if chuoi_gio.empty:
            return pd.Series(dtype="datetime64[ns]", index=chuoi_gio.index)

        if isinstance(chuoi_gio.dtype, pd.DatetimeTZDtype):
            return (
                chuoi_gio.dt.tz_convert("Asia/Ho_Chi_Minh")
                .dt.tz_localize(None)
                .astype("datetime64[ns]")
            )

        if pd.api.types.is_datetime64_any_dtype(chuoi_gio):
            return chuoi_gio.astype("datetime64[ns]")

        co_mui_gio = (
            chuoi_gio.dropna()
            .astype(str)
            .str.contains(r"(?:Z|[+-]\d{2}:\d{2})$", regex=True)
            .any()
        )
        if co_mui_gio:
            da_doi = pd.to_datetime(chuoi_gio, errors="coerce", utc=True)
            return (
                da_doi.dt.tz_convert("Asia/Ho_Chi_Minh")
                .dt.tz_localize(None)
                .astype("datetime64[ns]")
            )

        return pd.to_datetime(chuoi_gio, errors="coerce").astype("datetime64[ns]")

    @abstractmethod
    def thuc_hien(self, *args: Any, **kwargs: Any) -> Any:
        """Thuc thi buoc xu ly chinh cua lop con.

        Tham so:
            *args: cac doi so vi tri tuy theo lop con.
            **kwargs: cac doi so tu khoa tuy theo lop con.

        Tra ve:
            Ket qua sau khi xu ly.

        Ngoai le:
            LoiDuAnError: khi du lieu dau vao khong hop le.
        """

    def __repr__(self) -> str:
        """Tra ve chuoi bieu dien ngan gon cua doi tuong xu ly.

        Tham so:
            Khong co.

        Tra ve:
            Chuoi mo ta ten lop.

        Ngoai le:
            Khong co.
        """
        return f"{self.__class__.__name__}()"


class BoGhepNguon(BoXuLyDuLieu):
    """Ghep 3 bang tho (PM2.5, danh sach tram, thoi tiet) theo khoa co ten."""

    _COT_PM25 = ("cam_bien_id", "value", "period.datetimeFrom.local")
    _COT_TRAM = ("cam_bien_id", "ten_tram")
    _COT_THOI_TIET = ("thanh_pho", "time", "wind_speed_10m", "precipitation")

    def _chuan_bi_bang_tram(self, df_tram: pd.DataFrame) -> pd.DataFrame:
        """Loc cac cam bien muc tieu, kiem khoa trung va gan nhan thanh pho chuan.

        Tham so:
            df_tram: bang danh sach tram goc tu danh_sach_tram.csv.

        Tra ve:
            Bang tram da loc chi gom cam_bien_id, ten_tram va thanh_pho.

        Ngoai le:
            ThieuCotError: khi thieu cot bat buoc.
            LoiLamSachError: khi khoa cam_bien_id bi trung hoac ten tram khong khop quy tac.
        """
        self.kiem_tra_cot_bat_buoc(df_tram, self._COT_TRAM, "tram")
        tram = df_tram.copy()

        if tram["cam_bien_id"].duplicated().any():
            so_trung = int(tram["cam_bien_id"].duplicated().sum())
            raise LoiLamSachError(
                f"Bang tram co {so_trung} dong trung khoa 'cam_bien_id'."
            )

        ds_cam_bien = list(
            self._cau_hinh.get("api_openaq", {}).get("cam_bien", {}).values()
        )
        if ds_cam_bien:
            tram = tram[tram["cam_bien_id"].isin(ds_cam_bien)].copy()

        bang_chuan_hoa = dict(
            self._cau_hinh.get("lam_sach", {}).get("chuan_hoa_thanh_pho", {})
        )
        for nhan_chuan in set(bang_chuan_hoa.values()):
            bang_chuan_hoa.setdefault(nhan_chuan, nhan_chuan)

        ten_tram_sach = tram["ten_tram"].astype(str).str.strip()
        thanh_pho = ten_tram_sach.map(bang_chuan_hoa)

        if "khu_vuc" in tram.columns and thanh_pho.isna().any():
            khu_vuc_sach = tram["khu_vuc"].astype(str).str.strip()
            thanh_pho = thanh_pho.fillna(khu_vuc_sach.map(bang_chuan_hoa))

        if thanh_pho.isna().any():
            chua_khop = tram.loc[thanh_pho.isna(), "ten_tram"].tolist()
            raise LoiLamSachError(
                f"Khong anh xa duoc ten tram sang thanh pho chuan: {chua_khop}"
            )

        tram["thanh_pho"] = thanh_pho
        return tram[["cam_bien_id", "ten_tram", "thanh_pho"]].reset_index(drop=True)

    def thuc_hien(
        self,
        df_pm25: pd.DataFrame,
        df_tram: pd.DataFrame,
        df_thoi_tiet: pd.DataFrame,
    ) -> pd.DataFrame:
        """Ghep PM2.5 voi bang tram theo cam_bien_id, roi ghep voi thoi tiet.

        Tham so:
            df_pm25: bang du lieu PM2.5 theo gio tu OpenAQ.
            df_tram: bang danh sach tram tu danh_sach_tram.csv.
            df_thoi_tiet: bang thoi tiet theo gio tu Open-Meteo.

        Tra ve:
            Mot DataFrame tho da hop nhat du 3 nguon de truyen vao lam_sach(df).

        Ngoai le:
            ThieuCotError: khi mot trong 3 bang thieu cot bat buoc.
            LoiLamSachError: khi khoa ghep bi trung o bang phai.
        """
        self.kiem_tra_cot_bat_buoc(df_pm25, self._COT_PM25, "pm25")
        self.kiem_tra_cot_bat_buoc(df_thoi_tiet, self._COT_THOI_TIET, "thoi_tiet")

        pm25 = df_pm25.copy()
        tram = self._chuan_bi_bang_tram(df_tram)
        thoi_tiet = df_thoi_tiet.copy()

        ghep_1 = pm25.merge(
            tram,
            on="cam_bien_id",
            how="left",
            validate="many_to_one",
            indicator=True,
        )
        khong_khop_1 = int((ghep_1["_merge"] != "both").sum())
        nhat_ky.info(
            "Ghep 1 (PM2.5 + Tram): len(trai)=%d, len(phai)=%d, "
            "len(ket_qua)=%d, khong_khop=%d",
            len(pm25),
            len(tram),
            len(ghep_1),
            khong_khop_1,
        )
        if khong_khop_1 > 0:
            nhat_ky.warning(
                "Co %d dong PM2.5 khong khop cam_bien_id trong bang tram.",
                khong_khop_1,
            )
        ghep_1 = ghep_1.drop(columns="_merge")

        ghep_1["thoi_diem"] = self.chuan_hoa_moc_thoi_gian(
            ghep_1["period.datetimeFrom.local"]
        )
        thoi_tiet["thoi_diem"] = self.chuan_hoa_moc_thoi_gian(thoi_tiet["time"])
        thoi_tiet["thanh_pho"] = thoi_tiet["thanh_pho"].astype(str).str.strip()

        if thoi_tiet.duplicated(subset=["thanh_pho", "thoi_diem"]).any():
            so_trung_tt = int(
                thoi_tiet.duplicated(subset=["thanh_pho", "thoi_diem"]).sum()
            )
            raise LoiLamSachError(
                f"Bang thoi tiet co {so_trung_tt} dong trung khoa (thanh_pho, thoi_diem)."
            )

        cot_tt = ["thanh_pho", "thoi_diem", "wind_speed_10m", "precipitation"]
        ghep_2 = ghep_1.merge(
            thoi_tiet[cot_tt],
            on=["thanh_pho", "thoi_diem"],
            how="left",
            validate="many_to_one",
            indicator=True,
        )
        khong_khop_2 = int((ghep_2["_merge"] != "both").sum())
        nhat_ky.info(
            "Ghep 2 (PM2.5_Tram + Thoi tiet): len(trai)=%d, len(phai)=%d, "
            "len(ket_qua)=%d, khong_khop=%d",
            len(ghep_1),
            len(thoi_tiet),
            len(ghep_2),
            khong_khop_2,
        )
        if khong_khop_2 > 0:
            nhat_ky.warning(
                "Co %d dong khong khop (thanh_pho, thoi_diem) voi bang thoi tiet.",
                khong_khop_2,
            )
        ghep_2 = ghep_2.drop(columns="_merge")

        return ghep_2.reset_index(drop=True)


class BoLamSach(BoXuLyDuLieu):
    """Lam sach bang du lieu da hop nhat ve dung 10 cot chuan cua du an."""

    _ANH_XA_COT_BAT_BUOC: dict[str, tuple[str, ...]] = {
        "thoi_diem": ("thoi_diem", "period.datetimeFrom.local", "time"),
        "thanh_pho": ("thanh_pho", "ten_tram"),
        "cam_bien_id": ("cam_bien_id",),
        "pm25": ("pm25", "value"),
        "toc_do_gio_kmh": ("toc_do_gio_kmh", "wind_speed_10m"),
        "luong_mua_mm": ("luong_mua_mm", "precipitation"),
    }
    _COT_NEN: tuple[str, ...] = (
        "thoi_diem",
        "thanh_pho",
        "cam_bien_id",
        "pm25",
        "toc_do_gio_kmh",
        "luong_mua_mm",
    )
    _COT_SO: tuple[str, ...] = (
        "cam_bien_id",
        "pm25",
        "toc_do_gio_kmh",
        "luong_mua_mm",
    )

    def _bang_chuan_hoa_thanh_pho(self) -> dict[str, str]:
        """Tao tu dien chuan hoa ten thanh pho (bao gom ca nhan da chuan).

        Tham so:
            Khong co.

        Tra ve:
            Tu dien anh xa ten thanh pho goc sang 'Ha Noi' hoac 'TP.HCM'.

        Ngoai le:
            Khong co.
        """
        quy_tac = dict(
            self._cau_hinh.get("lam_sach", {}).get("chuan_hoa_thanh_pho", {})
        )
        for nhan_chuan in set(quy_tac.values()):
            quy_tac.setdefault(nhan_chuan, nhan_chuan)
        return quy_tac

    def _chuan_hoa_ten_cot(self, df: pd.DataFrame) -> pd.DataFrame:
        """Kiem tra du 6 cot dau vao va doi ten ve bo cot chuan.

        Tham so:
            df: bang du lieu dau vao (sau ghep_nguon hoac bang cung luoc do).

        Tra ve:
            Ban sao DataFrame gom du 6 cot nen da doi ve ten chuan.

        Ngoai le:
            ThieuCotError: khi thieu bat ky cot nen nao.
        """
        cot_thieu: list[str] = []
        anh_xa_chon: dict[str, str] = {}

        for cot_chuan, danh_sach_ten in self._ANH_XA_COT_BAT_BUOC.items():
            ten_khop = next((c for c in danh_sach_ten if c in df.columns), None)
            if ten_khop is None:
                cot_thieu.append(cot_chuan)
            else:
                anh_xa_chon[cot_chuan] = ten_khop

        if cot_thieu:
            raise ThieuCotError(
                f"Bang dau vao thieu cac cot bat buoc: {', '.join(cot_thieu)}"
            )

        ket_qua = pd.DataFrame(index=df.index)
        for cot_chuan, ten_goc in anh_xa_chon.items():
            ket_qua[cot_chuan] = df[ten_goc].copy()
        return ket_qua

    def _ep_kieu_va_thoi_gian(self, df: pd.DataFrame) -> pd.DataFrame:
        """Ep kieu so, chuan hoa moc thoi gian va chuan hoa nhan thanh pho.

        Tham so:
            df: bang du lieu da co du 6 cot nen theo ten chuan.

        Tra ve:
            Bang du lieu da ep dung kieu (datetime64[ns], so va chuoi thanh pho chuan).

        Ngoai le:
            Khong co.
        """
        ket_qua = df.copy()
        tong_kieu_sai = 0

        thieu_gio_truoc = int(ket_qua["thoi_diem"].isna().sum())
        ket_qua["thoi_diem"] = self.chuan_hoa_moc_thoi_gian(ket_qua["thoi_diem"])
        thieu_gio_sau = int(ket_qua["thoi_diem"].isna().sum())
        tong_kieu_sai += max(0, thieu_gio_sau - thieu_gio_truoc)

        for cot in self._COT_SO:
            thieu_truoc = int(ket_qua[cot].isna().sum())
            ket_qua[cot] = pd.to_numeric(ket_qua[cot], errors="coerce")
            thieu_sau = int(ket_qua[cot].isna().sum())
            tong_kieu_sai += max(0, thieu_sau - thieu_truoc)

        quy_tac = self._bang_chuan_hoa_thanh_pho()
        chuoi_tp = ket_qua["thanh_pho"].where(
            ket_qua["thanh_pho"].notna(), other=pd.NA
        )
        chuoi_tp_sach = chuoi_tp.astype("string").str.strip()
        tp_chuan = chuoi_tp_sach.map(quy_tac)
        so_chuan_hoa = int((chuoi_tp_sach.notna() & (chuoi_tp_sach != tp_chuan)).sum())
        ket_qua["thanh_pho"] = tp_chuan

        nhat_ky.info(
            "Ep kieu & chuan hoa: so_dong=%d, o_sai_kieu=%d, "
            "o_chuan_hoa_thanh_pho=%d",
            len(ket_qua),
            tong_kieu_sai,
            so_chuan_hoa,
        )
        return ket_qua

    def _xu_ly_thieu_va_ma_loi(self, df: pd.DataFrame) -> pd.DataFrame:
        """Doi ma loi cam bien va gia tri am thanh thieu, roi loai dong thieu.

        Tham so:
            df: bang du lieu sau buoc ep kieu va chuan hoa thoi gian.

        Tra ve:
            Bang du lieu khong con NaN va khong con ma loi cam bien o 6 cot nen.

        Ngoai le:
            LoiLamSachError: khi bang khac rong nhung co it nhat mot cot nen toan NaN.
        """
        ket_qua = df.copy()
        so_dong_truoc = len(ket_qua)

        if so_dong_truoc > 0:
            cot_toan_nan = [
                cot for cot in self._COT_NEN if ket_qua[cot].isna().all()
            ]
            if cot_toan_nan:
                raise LoiLamSachError(
                    "Cac cot bat buoc bi thieu toan bo (toan NaN): "
                    f"{', '.join(cot_toan_nan)}"
                )

        # Doc ma loi cam bien PM2.5 tu cau_hinh.yaml (mac dinh [985.0] neu chua khai)
        ma_loi = [
            float(x)
            for x in self._cau_hinh.get("lam_sach", {}).get("ma_loi_pm25", [985.0])
        ]
        mat_na_loi = ket_qua["pm25"].isin(ma_loi)
        so_ma_loi = int(mat_na_loi.sum())
        ket_qua["pm25"] = ket_qua["pm25"].where(~mat_na_loi)

        # Giu pm25 == 0.0 theo quy uoc nhom; chi doi gia tri am (< 0) thanh thieu
        so_am = int(
            (ket_qua["pm25"] < 0).sum()
            + (ket_qua["toc_do_gio_kmh"] < 0).sum()
            + (ket_qua["luong_mua_mm"] < 0).sum()
        )
        ket_qua["pm25"] = ket_qua["pm25"].where(ket_qua["pm25"] >= 0)
        ket_qua["toc_do_gio_kmh"] = ket_qua["toc_do_gio_kmh"].where(
            ket_qua["toc_do_gio_kmh"] >= 0
        )
        ket_qua["luong_mua_mm"] = ket_qua["luong_mua_mm"].where(
            ket_qua["luong_mua_mm"] >= 0
        )

        # Loai dong thieu o 6 cot nen (khong noi suy PM2.5)
        ket_qua = ket_qua.dropna(subset=list(self._COT_NEN)).copy()
        ket_qua["cam_bien_id"] = ket_qua["cam_bien_id"].astype("int64")
        ket_qua["pm25"] = ket_qua["pm25"].astype("float64")
        ket_qua["toc_do_gio_kmh"] = ket_qua["toc_do_gio_kmh"].astype("float64")
        ket_qua["luong_mua_mm"] = ket_qua["luong_mua_mm"].astype("float64")
        ket_qua["thanh_pho"] = ket_qua["thanh_pho"].astype(str)

        so_dong_loai = so_dong_truoc - len(ket_qua)
        nhat_ky.info(
            "Xu ly thieu & ma loi: truoc=%d, ma_loi_pm25=%d, gia_tri_am=%d, "
            "loai_bo=%d, con_lai=%d",
            so_dong_truoc,
            so_ma_loi,
            so_am,
            so_dong_loai,
            len(ket_qua),
        )
        return ket_qua.reset_index(drop=True)

    def _khu_ban_ghi_trung(self, df: pd.DataFrame) -> pd.DataFrame:
        """Loai bo cac ban ghi trung theo khoa chinh (cam_bien_id, thoi_diem).

        Tham so:
            df: bang du lieu sau khi da xu ly gia tri thieu va ma loi.

        Tra ve:
            Bang du lieu khong con dong trung khoa (cam_bien_id, thoi_diem),
            da sap xep theo cam_bien_id va thoi_diem.

        Ngoai le:
            Khong co.
        """
        ket_qua = df.copy()
        so_dong_truoc = len(ket_qua)

        ket_qua = ket_qua.sort_values(
            by=["cam_bien_id", "thoi_diem"], kind="mergesort"
        )
        ket_qua = ket_qua.drop_duplicates(
            subset=["cam_bien_id", "thoi_diem"], keep="first"
        )
        so_trung = so_dong_truoc - len(ket_qua)

        nhat_ky.info(
            "Khu trung (cam_bien_id, thoi_diem): truoc=%d, loai_bo=%d, con_lai=%d",
            so_dong_truoc,
            so_trung,
            len(ket_qua),
        )
        return ket_qua.reset_index(drop=True)

    def _tao_cot_dan_xuat(self, df: pd.DataFrame) -> pd.DataFrame:
        """Tao 4 cot dan xuat theo nguong trong cau_hinh.yaml va chot dung 10 cot.

        Tham so:
            df: bang du lieu sau buoc khu ban ghi trung.

        Tra ve:
            Bang DataFrame sach gom dung 10 cot theo thu tu quy uoc cua du an.

        Ngoai le:
            Khong co.
        """
        ket_qua = df.copy()
        muc_ls = self._cau_hinh.get("lam_sach", {})

        nguong_pm25 = float(muc_ls["nguong_pm25_an_toan"])
        nguong_gio_lang = float(muc_ls["nguong_gio_lang"])
        nguong_gio_manh = float(muc_ls["nguong_gio_manh"])
        thang_mua_mua = list(muc_ls.get("thang_mua_mua", [5, 6, 7, 8, 9, 10]))

        ket_qua["muc_gio"] = np.where(
            ket_qua["toc_do_gio_kmh"] < nguong_gio_lang,
            "Lang gio",
            np.where(
                ket_qua["toc_do_gio_kmh"] < nguong_gio_manh,
                "Gio vua",
                "Gio manh",
            ),
        )
        ket_qua["co_mua"] = (ket_qua["luong_mua_mm"] > 0.0).astype(bool)
        ket_qua["vuot_nguong"] = (ket_qua["pm25"] > nguong_pm25).astype(bool)
        ket_qua["mua_trong_nam"] = np.where(
            ket_qua["thoi_diem"].dt.month.isin(thang_mua_mua),
            "Mua mua",
            "Mua kho",
        )

        ket_qua = ket_qua[list(COT_DAU_RA)].reset_index(drop=True)
        nhat_ky.info(
            "Hoan tat lam sach: so_dong_ra=%d, so_cot=%d",
            len(ket_qua),
            len(ket_qua.columns),
        )
        return ket_qua

    def thuc_hien(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chay tron ven quy trinh lam sach du lieu ve dung 10 cot chuan.

        Tham so:
            df: bang du lieu tho can lam sach (khong bi sua truc tiep).

        Tra ve:
            Bang DataFrame sach gom dung 10 cot theo dung thu tu va kieu du lieu.

        Ngoai le:
            ThieuCotError: khi bang thieu cot bat buoc.
            LoiLamSachError: khi co cot bat buoc toan NaN.
        """
        nhat_ky.info("Bat dau lam sach: so_dong_vao=%d", len(df))
        ket_qua = self._chuan_hoa_ten_cot(df)
        ket_qua = self._ep_kieu_va_thoi_gian(ket_qua)
        ket_qua = self._xu_ly_thieu_va_ma_loi(ket_qua)
        ket_qua = self._khu_ban_ghi_trung(ket_qua)
        ket_qua = self._tao_cot_dan_xuat(ket_qua)
        return ket_qua


def ghep_nguon(
    df_pm25: pd.DataFrame,
    df_tram: pd.DataFrame,
    df_thoi_tiet: pd.DataFrame,
    cau_hinh: CauHinhDuAn | dict[str, Any] | None = None,
) -> pd.DataFrame:
    """Ham vo mong ghep 3 bang nguon (PM2.5, tram, thoi tiet) thanh mot DataFrame.

    Tham so:
        df_pm25: bang du lieu PM2.5 theo gio tu OpenAQ.
        df_tram: bang danh sach tram tu danh_sach_tram.csv.
        df_thoi_tiet: bang du lieu thoi tiet tu Open-Meteo.
        cau_hinh: cau hinh du an tuy chon (mac dinh doc tu cau_hinh.yaml).

    Tra ve:
        Bang DataFrame tho da ghep du 3 nguon.

    Ngoai le:
        ThieuCotError: khi thieu cot bat buoc o mot trong 3 bang.
        LoiLamSachError: khi khoa ghep khong hop le hoac bi trung.
    """
    bo_ghep = BoGhepNguon(cau_hinh=cau_hinh)
    return bo_ghep.thuc_hien(df_pm25, df_tram, df_thoi_tiet)


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Ham cong khai vo mong lam sach du lieu ve dung 10 cot chuan.

    Tham so:
        df: bang du lieu dau vao (khong bi sua truc tiep).

    Tra ve:
        Bang DataFrame sach gom dung 10 cot theo thu tu quy uoc.

    Ngoai le:
        ThieuCotError: khi bang dau vao thieu cot bat buoc.
        LoiLamSachError: khi bang co cot bat buoc toan NaN.
    """
    bo_lam_sach = BoLamSach()
    return bo_lam_sach.thuc_hien(df)


class BoThongKeLamSach(BoXuLyDuLieu):
    """Tinh thong ke 4 nhom khuyet tat du lieu giua bang truoc va sau lam sach."""

    def _dem_kieu_sai_va_chuan_hoa_cot(
        self, df: pd.DataFrame
    ) -> tuple[pd.DataFrame, int]:
        """Chuan hoa 6 cot nen va dem so o bi sai kieu khi ep kieu.

        Tham so:
            df: bang du lieu can kiem tra (truoc hoac sau lam sach).

        Tra ve:
            Cap (bang da ep kieu, so o sai kieu kieu int).

        Ngoai le:
            ThieuCotError: khi bang thieu cot bat buoc.
        """
        bo_ls = BoLamSach(cau_hinh=self._cau_hinh)
        bang = bo_ls._chuan_hoa_ten_cot(df)
        so_kieu_sai = 0

        gio_goc = bang["thoi_diem"]
        gio_moi = self.chuan_hoa_moc_thoi_gian(gio_goc)
        so_kieu_sai += int((gio_goc.notna() & gio_moi.isna()).sum())
        bang["thoi_diem"] = gio_moi

        for cot in BoLamSach._COT_SO:
            goc = bang[cot]
            moi = pd.to_numeric(goc, errors="coerce")
            so_kieu_sai += int((goc.notna() & moi.isna()).sum())
            bang[cot] = moi

        return bang, int(so_kieu_sai)

    def _dem_gia_tri_thieu(self, bang_ep_kieu: pd.DataFrame) -> int:
        """Dem tong so o thieu (bao gom NaN, ma loi PM2.5 va gia tri am).

        Tham so:
            bang_ep_kieu: bang 6 cot nen da ep kieu so va thoi gian.

        Tra ve:
            Tong so o thieu/loi kieu int.

        Ngoai le:
            Khong co.
        """
        ma_loi = [
            float(x)
            for x in self._cau_hinh.get("lam_sach", {}).get("ma_loi_pm25", [985.0])
        ]
        so_o_nan = int(bang_ep_kieu[list(BoLamSach._COT_NEN)].isna().sum().sum())
        so_o_loi = int(bang_ep_kieu["pm25"].isin(ma_loi).sum())
        so_o_am = int(
            (bang_ep_kieu["pm25"] < 0).sum()
            + (bang_ep_kieu["toc_do_gio_kmh"] < 0).sum()
            + (bang_ep_kieu["luong_mua_mm"] < 0).sum()
        )
        return int(so_o_nan + so_o_loi + so_o_am)

    def _dem_ban_ghi_trung(self, bang_ep_kieu: pd.DataFrame) -> int:
        """Dem so dong du trung khoa (cam_bien_id, thoi_diem) tren cac dong hop le.

        Tham so:
            bang_ep_kieu: bang 6 cot nen da ep kieu so va thoi gian.

        Tra ve:
            So dong trung khoa bi loai bo kieu int.

        Ngoai le:
            Khong co.
        """
        ma_loi = [
            float(x)
            for x in self._cau_hinh.get("lam_sach", {}).get("ma_loi_pm25", [985.0])
        ]
        hop_le = bang_ep_kieu.copy()
        hop_le["pm25"] = hop_le["pm25"].where(~hop_le["pm25"].isin(ma_loi))
        hop_le["pm25"] = hop_le["pm25"].where(hop_le["pm25"] >= 0)
        hop_le["toc_do_gio_kmh"] = hop_le["toc_do_gio_kmh"].where(
            hop_le["toc_do_gio_kmh"] >= 0
        )
        hop_le["luong_mua_mm"] = hop_le["luong_mua_mm"].where(
            hop_le["luong_mua_mm"] >= 0
        )
        hop_le = hop_le.dropna(subset=list(BoLamSach._COT_NEN))
        if hop_le.empty:
            return 0
        return int(hop_le.duplicated(subset=["cam_bien_id", "thoi_diem"]).sum())

    def _dem_danh_muc_chuan_hoa(self, df_goc: pd.DataFrame) -> int:
        """Dem so o danh muc thanh pho/tram da duoc chuan hoa sang nhan chuan.

        Tham so:
            df_goc: bang du lieu truoc lam sach.

        Tra ve:
            So o chuoi goc khac nhan chuan nhung anh xa duoc theo cau_hinh.yaml.

        Ngoai le:
            Khong co.
        """
        cot_nguon = "ten_tram" if "ten_tram" in df_goc.columns else "thanh_pho"
        if cot_nguon not in df_goc.columns:
            return 0

        bo_ls = BoLamSach(cau_hinh=self._cau_hinh)
        quy_tac = bo_ls._bang_chuan_hoa_thanh_pho()

        goc = df_goc[cot_nguon].where(df_goc[cot_nguon].notna(), other=pd.NA)
        goc_str = goc.astype("string")
        chuan = goc_str.str.strip().map(quy_tac)
        da_doi = goc_str.notna() & chuan.notna() & (goc_str != chuan)
        return int(da_doi.sum())

    def thuc_hien(
        self, truoc: pd.DataFrame, sau: pd.DataFrame
    ) -> dict[str, int]:
        """Tinh 4 chi so thong ke lam sach giua bang truoc va bang sau.

        Tham so:
            truoc: bang du lieu tho truoc khi lam sach.
            sau: bang du lieu sach sau khi chay lam_sach.

        Tra ve:
            Tu dien gom dung 4 khoa:
            - "gia_tri_thieu" (int): so o thieu + ma loi PM2.5 + gia tri am duoc xu ly.
            - "ban_ghi_trung" (int): so dong du trung khoa (cam_bien_id, thoi_diem).
            - "kieu_sai" (int): so o sai kieu bi coerce thanh NaN/NaT khi ep kieu.
            - "danh_muc_chuan_hoa" (int): so o ten thanh pho/tram duoc chuan hoa.

        Ngoai le:
            ThieuCotError: khi bang truoc hoac sau thieu cot bat buoc.
        """
        bang_truoc, kieu_sai_truoc = self._dem_kieu_sai_va_chuan_hoa_cot(truoc)
        bang_sau, kieu_sai_sau = self._dem_kieu_sai_va_chuan_hoa_cot(sau)

        # Chi tinh cac o thieu goc (khong tinh trung lap voi o sai kieu)
        thieu_truoc = max(0, self._dem_gia_tri_thieu(bang_truoc) - kieu_sai_truoc)
        thieu_sau = max(0, self._dem_gia_tri_thieu(bang_sau) - kieu_sai_sau)

        ket_qua = {
            "gia_tri_thieu": int(max(0, thieu_truoc - thieu_sau)),
            "ban_ghi_trung": int(
                max(
                    0,
                    self._dem_ban_ghi_trung(bang_truoc)
                    - self._dem_ban_ghi_trung(bang_sau),
                )
            ),
            "kieu_sai": int(max(0, kieu_sai_truoc - kieu_sai_sau)),
            "danh_muc_chuan_hoa": int(self._dem_danh_muc_chuan_hoa(truoc)),
        }
        nhat_ky.info("Thong ke lam sach: %s", ket_qua)
        return ket_qua


def thong_ke_lam_sach(
    truoc: pd.DataFrame, sau: pd.DataFrame
) -> dict[str, int]:
    """Ham cong khai vo mong thong ke 4 nhom khuyet tat da xu ly khi lam sach.

    Tham so:
        truoc: bang du lieu tho truoc khi goi lam_sach.
        sau: bang du lieu sach tra ve tu lam_sach.

    Tra ve:
        Tu dien gom dung 4 khoa: 'gia_tri_thieu', 'ban_ghi_trung',
        'kieu_sai', 'danh_muc_chuan_hoa' voi gia tri la int cua Python.

    Ngoai le:
        ThieuCotError: khi bang truoc hoac sau thieu cot bat buoc.
    """
    bo_thong_ke = BoThongKeLamSach()
    return bo_thong_ke.thuc_hien(truoc, sau)