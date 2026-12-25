from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from .phan_tich import PhanTichBuiMin


class VeBieuDo:
    """Ve va luu cac bieu do PNG tra loi cau hoi phan tich tu mot doi tuong PhanTichBuiMin."""

    # Mau theo thu tu co dinh cho tung thanh pho (bang mau da kiem tra cho nguoi mu mau).
    MAU_THANH_PHO = ("#257de0", "#f47230", "#00b894", "#f2a600")
    MAU_CHU = "#191919"
    MAU_CHU_PHU = "#666666"
    MAU_LUOI = "#e7e7e7"
    NHAN_DIEU_KIEN = {
        PhanTichBuiMin.BAT_LOI: "Lặng gió & không mưa",
        PhanTichBuiMin.TRUNG_GIAN: "Gió vừa & không mưa",
        PhanTichBuiMin.THUAN_LOI: "Gió mạnh hoặc có mưa",
    }

    def __init__(self, phan_tich: PhanTichBuiMin, dpi: int = 150) -> None:
        """Nhan doi tuong phan tich da tinh san de lay so lieu ve bieu do.

        Tham so:
            phan_tich: doi tuong PhanTichBuiMin chua bang du lieu da kiem tra.
            dpi: do phan giai anh xuat ra, toi thieu 150.

        Tra ve:
            Khong co.

        Ngoai le:
            ValueError: khi dpi nho hon 150.
        """
        if dpi < 150:
            raise ValueError(f"Do phan giai phai tu 150 dpi tro len, nhan duoc {dpi}.")
        self._phan_tich = phan_tich
        self._dpi = dpi

    @property
    def dpi(self) -> int:
        """Tra ve do phan giai dung khi luu anh.

        Tra ve:
            So nguyen dpi.
        """
        return self._dpi

    def _mau_cua(self, thanh_pho: str) -> str:
        """Tra ve mau co dinh cua mot thanh pho theo thu tu trong du lieu."""
        vi_tri = self._phan_tich.cac_thanh_pho.index(thanh_pho)
        return self.MAU_THANH_PHO[vi_tri % len(self.MAU_THANH_PHO)]

    def _tao_hinh(self, tieu_de: str) -> tuple[Figure, Axes]:
        """Tao hinh moi voi luoi mo va khung truc gon."""
        hinh = Figure(figsize=(9, 5.5), layout="constrained")
        truc = hinh.subplots()
        truc.set_title(tieu_de, loc="left", fontsize=13, color=self.MAU_CHU)
        truc.grid(axis="y", color=self.MAU_LUOI, linewidth=0.8)
        truc.set_axisbelow(True)
        for canh in ("top", "right"):
            truc.spines[canh].set_visible(False)
        truc.tick_params(colors=self.MAU_CHU_PHU)
        return hinh, truc

    def _luu(self, hinh: Figure, thu_muc_ra: Path, ten_tep: str) -> Path:
        """Luu hinh vao thu muc ra va tra ve duong dan tep PNG."""
        duong_dan = thu_muc_ra / ten_tep
        hinh.savefig(duong_dan, dpi=self._dpi, facecolor="white")
        return duong_dan

    def _ve_cot_nhom(self, truc: Axes, bang: pd.DataFrame, dinh_dang: str) -> None:
        """Ve cot nhom: moi dong cua bang la mot nhom tren truc x, moi cot la mot thanh pho."""
        vi_tri = np.arange(len(bang.index))
        so_tp = len(bang.columns)
        be_rong = 0.8 / so_tp
        for i, tp in enumerate(bang.columns):
            gia_tri = bang[tp].to_numpy(dtype=float)
            cac_cot = truc.bar(
                vi_tri + (i - (so_tp - 1) / 2) * be_rong,
                np.nan_to_num(gia_tri),
                width=be_rong * 0.92,
                color=self._mau_cua(tp),
                label=tp,
            )
            nhan = ["n/a" if np.isnan(v) else format(v, dinh_dang) for v in gia_tri]
            truc.bar_label(cac_cot, labels=nhan, padding=3, color=self.MAU_CHU, fontsize=9)
        truc.set_xticks(vi_tri)

    def ve_ty_le_theo_dieu_kien(self, thu_muc_ra: Path) -> Path:
        """Ve ty le phan tram gio vuot nguong theo ba nhom dieu kien thoi tiet.

        Tham so:
            thu_muc_ra: thu muc da ton tai de luu anh.

        Tra ve:
            Duong dan tep h1_ty_le_vuot_theo_dieu_kien.png.
        """
        bang = self._phan_tich.ty_le_vuot_theo_dieu_kien().T
        nam = self._phan_tich.bang["thoi_diem"].dt.year
        hinh, truc = self._tao_hinh(
            "Tỷ lệ giờ PM2.5 vượt ngưỡng theo điều kiện gió và mưa "
            f"({nam.min()}–{nam.max()})"
        )
        self._ve_cot_nhom(truc, bang, ".1f")
        truc.set_xticklabels([self.NHAN_DIEU_KIEN[dk] for dk in bang.index])
        truc.set_xlabel("Điều kiện thời tiết trong giờ quan trắc", color=self.MAU_CHU_PHU)
        truc.set_ylabel("Tỷ lệ giờ vượt ngưỡng (%)", color=self.MAU_CHU_PHU)
        truc.set_ylim(0, 105)
        truc.legend(title="Thành phố", frameon=False)
        return self._luu(hinh, thu_muc_ra, "h1_ty_le_vuot_theo_dieu_kien.png")

    def ve_he_so_theo_mua(self, thu_muc_ra: Path) -> Path:
        """Ve he so chenh lech (lan) giua gio bat loi va gio thuan loi theo tung mua.

        Tham so:
            thu_muc_ra: thu muc da ton tai de luu anh.

        Tra ve:
            Duong dan tep h2_he_so_chenh_lech_theo_mua.png.
        """
        bang = self._phan_tich.he_so_chenh_lech(theo_mua=True).unstack("thanh_pho")
        hinh, truc = self._tao_hinh(
            "Giờ lặng gió, không mưa có tỷ lệ vượt ngưỡng gấp bao nhiêu lần giờ gió mạnh/có mưa"
        )
        self._ve_cot_nhom(truc, bang, ".2f")
        truc.axhline(
            1, color=self.MAU_CHU_PHU, linestyle="--", linewidth=1,
            label="Bằng nhau (1 lần)",
        )
        truc.set_xticklabels(list(bang.index))
        truc.set_xlabel("Mùa trong năm", color=self.MAU_CHU_PHU)
        truc.set_ylabel("Hệ số chênh lệch (lần)", color=self.MAU_CHU_PHU)
        truc.set_ylim(bottom=0)
        truc.legend(title="Thành phố", frameon=False)
        return self._luu(hinh, thu_muc_ra, "h2_he_so_chenh_lech_theo_mua.png")

    def ve_pm25_theo_thang(self, thu_muc_ra: Path) -> Path:
        """Ve duong PM2.5 trung binh theo thang cua tung thanh pho.

        Tham so:
            thu_muc_ra: thu muc da ton tai de luu anh.

        Tra ve:
            Duong dan tep h3_pm25_trung_binh_theo_thang.png.
        """
        bang = self._phan_tich.pm25_trung_binh_theo_thang()
        hinh, truc = self._tao_hinh("Nồng độ PM2.5 trung bình theo tháng")
        for tp in bang.columns:
            truc.plot(
                bang.index, bang[tp], color=self._mau_cua(tp), linewidth=2,
                marker="o", markersize=4, label=tp,
            )
        truc.set_xlabel("Tháng", color=self.MAU_CHU_PHU)
        truc.set_ylabel("PM2.5 trung bình (µg/m³)", color=self.MAU_CHU_PHU)
        truc.set_ylim(bottom=0)
        truc.legend(title="Thành phố", frameon=False)
        hinh.autofmt_xdate()
        return self._luu(hinh, thu_muc_ra, "h3_pm25_trung_binh_theo_thang.png")

    def ve_tat_ca(self, thu_muc_ra: str | Path) -> list[Path]:
        """Ve va luu toan bo bieu do vao thu muc ra, tao thu muc neu chua co.

        Tham so:
            thu_muc_ra: thu muc luu anh PNG.

        Tra ve:
            Danh sach duong dan cac tep PNG da luu, theo thu tu h1, h2, h3.
        """
        thu_muc = Path(thu_muc_ra)
        thu_muc.mkdir(parents=True, exist_ok=True)
        return [
            self.ve_ty_le_theo_dieu_kien(thu_muc),
            self.ve_he_so_theo_mua(thu_muc),
            self.ve_pm25_theo_thang(thu_muc),
        ]

    def __repr__(self) -> str:
        """Tra ve chuoi mo ta ngan gon doi tuong ve bieu do.

        Tra ve:
            Chuoi gom doi tuong phan tich ben trong va dpi.
        """
        return f"VeBieuDo(phan_tich={self._phan_tich!r}, dpi={self._dpi})"


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Ve cac bieu do tra loi cau hoi phan tich va luu thanh tep PNG.

    Tham so:
        df: bang du lieu da lam sach.
        thu_muc_ra: thu muc luu anh; chi ghi tep vao thu muc nay.

    Tra ve:
        Danh sach duong dan cac tep PNG da luu.

    Ngoai le:
        ThieuCotError: khi df thieu cot bat buoc.
        BangRongError: khi df khong co dong nao.
        CotToanGiaTriThieuError: khi mot cot bat buoc chi chua gia tri thieu.
    """
    return VeBieuDo(PhanTichBuiMin(df)).ve_tat_ca(thu_muc_ra)