import json
import logging
import os
import time
from pathlib import Path
from typing import Any

import pandas as pd
import requests

from .lop_co_so import LoiNapDuLieuError, TrinhNapDuLieu

nhat_ky = logging.getLogger(__name__)


class TrinhNapCSV(TrinhNapDuLieu):
    """Nap du lieu tu tep CSV (vi du: bang danh sach tram)."""

    def nap(self) -> pd.DataFrame:
        """Doc tep CSV tu duong dan da cau hinh.

        Tham so:
            Khong co.

        Tra ve:
            Bang DataFrame chua du lieu trong tep CSV.

        Ngoai le:
            LoiNapDuLieuError: khi tep khong ton tai hoac doc that bai.
        """
        if not self.duong_dan.exists():
            raise LoiNapDuLieuError(f"Khong tim thay tep CSV: {self.duong_dan}")
        try:
            df = pd.read_csv(self.duong_dan)
            nhat_ky.info("Da nap %d dong tu %s", len(df), self.duong_dan)
            return df
        except Exception as loi:
            raise LoiNapDuLieuError(f"Loi doc tep {self.duong_dan}: {loi}") from loi


class TrinhNapOpenAQ(TrinhNapDuLieu):
    """Nap va (tuy chon) tai du lieu PM2.5 theo gio + danh sach tram tu OpenAQ v3."""

    def __init__(
        self,
        duong_dan: str | Path,
        cau_hinh_api: dict[str, Any] | None = None,
        cam_bien_id: int | None = None,
        cho_phep_tai_api: bool = False,
    ) -> None:
        """Khoi tao trinh nap du lieu PM2.5 tu OpenAQ v3.

        Tham so:
            duong_dan: duong dan tep cache JSON hoac CSV danh sach tram.
            cau_hinh_api: tu dien tham so API OpenAQ tu cau_hinh.yaml.
            cam_bien_id: ma cam bien PM2.5 can gan vao DataFrame (neu co).
            cho_phep_tai_api: bat True neu duoc phep goi API khi thieu cache.

        Tra ve:
            Khong co.

        Ngoai le:
            Khong co.
        """
        super().__init__(duong_dan)
        self.cau_hinh_api = cau_hinh_api or {}
        self.cam_bien_id = cam_bien_id
        self.cho_phep_tai_api = cho_phep_tai_api

    def _lay_headers(self) -> dict[str, str]:
        ten_bien = self.cau_hinh_api.get("bien_moi_truong_key", "OPENAQ_API_KEY")
        khoa = os.environ.get(ten_bien)
        if not khoa:
            raise LoiNapDuLieuError(
                f"Thieu bien moi truong '{ten_bien}'. Hay thiet lap API key truoc khi tai."
            )
        return {"X-API-Key": khoa}

    def _goi_api(self, endpoint: str, tham_so: dict[str, Any]) -> dict[str, Any]:
        url = self.cau_hinh_api["url_goc"] + endpoint
        headers = self._lay_headers()
        timeout = self.cau_hinh_api.get("timeout_giay", 30)
        try:
            r = requests.get(url, headers=headers, params=tham_so, timeout=timeout)
            if r.status_code == 429:
                cho = self.cau_hinh_api.get("cho_khi_429_giay", 60)
                nhat_ky.warning("Gap HTTP 429 tai %s, tam nghi %ds...", endpoint, cho)
                time.sleep(cho)
                r = requests.get(url, headers=headers, params=tham_so, timeout=timeout)
            r.raise_for_status()
            time.sleep(self.cau_hinh_api.get("nghi_giua_trang_giay", 1.1))
            return r.json()
        except requests.RequestException as loi:
            raise LoiNapDuLieuError(f"Loi goi OpenAQ {endpoint}: {loi}") from loi

    def _lay_tat_ca_trang(
        self, endpoint: str, tham_so: dict[str, Any]
    ) -> list[dict[str, Any]]:
        moi_trang = self.cau_hinh_api.get("so_dong_moi_trang", 1000)
        ket_qua: list[dict[str, Any]] = []
        trang = 1
        while True:
            tham_so_trang = {**tham_so, "limit": moi_trang, "page": trang}
            phan_hoi = self._goi_api(endpoint, tham_so_trang)
            ban_ghi = phan_hoi.get("results", [])
            ket_qua.extend(ban_ghi)
            if len(ban_ghi) < moi_trang:
                break
            trang += 1
        return ket_qua

    def tai_danh_sach_tram(self, duong_dan_csv: str | Path) -> pd.DataFrame:
        """Tai danh sach tram PM2.5 tai Viet Nam va luu ra CSV neu chua co cache.

        Tham so:
            duong_dan_csv: noi luu tep danh_sach_tram.csv trong data/raw/.

        Tra ve:
            Bang DataFrame chua thong tin cac tram quan trac.

        Ngoai le:
            LoiNapDuLieuError: khi chua co tep va khong duoc phep goi API.
        """
        tep = Path(duong_dan_csv)
        if tep.exists():
            return TrinhNapCSV(tep).nap()
        if not self.cho_phep_tai_api:
            raise LoiNapDuLieuError(f"Thieu tep cache danh sach tram: {tep}")

        vi_tri = self._lay_tat_ca_trang(
            "/locations",
            {
                "iso": self.cau_hinh_api.get("ma_quoc_gia", "VN"),
                "parameters_id": self.cau_hinh_api.get("ma_thong_so_pm25", 2),
            },
        )
        cac_dong = []
        for vt in vi_tri:
            for cb in vt.get("sensors", []):
                if cb.get("parameter", {}).get("name") == "pm25":
                    cac_dong.append(
                        {
                            "vi_tri_id": vt["id"],
                            "ten_tram": vt["name"],
                            "khu_vuc": vt.get("locality"),
                            "vi_do": (vt.get("coordinates") or {}).get("latitude"),
                            "kinh_do": (vt.get("coordinates") or {}).get("longitude"),
                            "cam_bien_id": cb["id"],
                            "bat_dau_utc": (vt.get("datetimeFirst") or {}).get("utc"),
                            "ket_thuc_utc": (vt.get("datetimeLast") or {}).get("utc"),
                            "nha_cung_cap": (vt.get("provider") or {}).get("name"),
                            "giay_phep": ", ".join(
                                gp["name"] for gp in (vt.get("licenses") or [])
                            ),
                        }
                    )

        df_tram = pd.DataFrame(cac_dong)
        tep.parent.mkdir(parents=True, exist_ok=True)
        df_tram.to_csv(tep, index=False, encoding="utf-8")
        nhat_ky.info("Da tai va luu %d cam bien vao %s", len(df_tram), tep)
        return df_tram

    def tai_mot_nam(self, cam_bien_id: int, nam: int) -> pd.DataFrame:
        """Tai du lieu PM2.5 theo gio cua mot cam bien trong dung 1 nam gio VN (UTC+7).

        Tham so:
            cam_bien_id: ma cam bien PM2.5 tren OpenAQ.
            nam: nam can tai (vi du: 2022).

        Tra ve:
            Bang DataFrame da lam phang kem cot cam_bien_id.

        Ngoai le:
            LoiNapDuLieuError: khi thieu cache va khong bat co tai API.
        """
        if not self.duong_dan.exists():
            if not self.cho_phep_tai_api:
                raise LoiNapDuLieuError(f"Thieu tep cache PM2.5: {self.duong_dan}")

            # Lui 7 tieng UTC de khop dung 00:00:00 -> 23:59:59 gio Viet Nam
            tu_ngay_utc = f"{nam - 1}-12-31T17:00:00Z"
            den_ngay_utc = f"{nam}-12-31T16:59:59Z"
            nhat_ky.info("Dang tai OpenAQ cam bien %d nam %d...", cam_bien_id, nam)
            du_lieu = self._lay_tat_ca_trang(
                f"/sensors/{cam_bien_id}/hours",
                {"datetime_from": tu_ngay_utc, "datetime_to": den_ngay_utc},
            )
            self.duong_dan.parent.mkdir(parents=True, exist_ok=True)
            with self.duong_dan.open("w", encoding="utf-8") as f:
                json.dump(du_lieu, f, ensure_ascii=False)
            nhat_ky.info("Da luu %d ban ghi vao %s", len(du_lieu), self.duong_dan)

        self.cam_bien_id = cam_bien_id
        return self.nap()

    def nap(self) -> pd.DataFrame:
        """Doc tep JSON OpenAQ tu bo dem offline va lam phang thanh DataFrame.

        Tham so:
            Khong co.

        Tra ve:
            Bang DataFrame du lieu PM2.5 theo gio.

        Ngoai le:
            LoiNapDuLieuError: khi tep khong ton tai hoac JSON bi hong.
        """
        if not self.duong_dan.exists():
            raise LoiNapDuLieuError(f"Khong tim thay tep JSON: {self.duong_dan}")
        try:
            with self.duong_dan.open("r", encoding="utf-8") as f:
                du_lieu = json.load(f)
            df = pd.json_normalize(du_lieu)
            if self.cam_bien_id is not None:
                df["cam_bien_id"] = self.cam_bien_id
            nhat_ky.info("Da nap %d dong tu %s", len(df), self.duong_dan)
            return df
        except Exception as loi:
            raise LoiNapDuLieuError(f"Loi doc JSON {self.duong_dan}: {loi}") from loi


class TrinhNapThoiTiet(TrinhNapDuLieu):
    """Nap va (tuy chon) tai du lieu gio va luong mua theo gio tu Open-Meteo."""

    def __init__(
        self,
        duong_dan: str | Path,
        thanh_pho: str | None = None,
        cau_hinh_api: dict[str, Any] | None = None,
        cho_phep_tai_api: bool = False,
    ) -> None:
        """Khoi tao trinh nap du lieu thoi tiet tu Open-Meteo.

        Tham so:
            duong_dan: duong dan tep cache JSON thoi tiet.
            thanh_pho: ten thanh pho can gan vao cot thanh_pho (neu co).
            cau_hinh_api: tu dien tham so API Open-Meteo tu cau_hinh.yaml.
            cho_phep_tai_api: bat True neu duoc phep goi API khi thieu cache.

        Tra ve:
            Khong co.

        Ngoai le:
            Khong co.
        """
        super().__init__(duong_dan)
        self.thanh_pho = thanh_pho
        self.cau_hinh_api = cau_hinh_api or {}
        self.cho_phep_tai_api = cho_phep_tai_api

    def tai_neu_chua_co(self, vi_do: float, kinh_do: float) -> pd.DataFrame:
        """Tai du lieu thoi tiet Open-Meteo cho mot thanh pho neu chua co tep cache.

        Tham so:
            vi_do: vi do cua thanh pho.
            kinh_do: kinh do cua thanh pho.

        Tra ve:
            Bang DataFrame gom time, wind_speed_10m, precipitation va thanh_pho.

        Ngoai le:
            LoiNapDuLieuError: khi goi API that bai hoac thieu tep cache.
        """
        if not self.duong_dan.exists():
            if not self.cho_phep_tai_api:
                raise LoiNapDuLieuError(f"Thieu tep cache thoi tiet: {self.duong_dan}")

            params = {
                "latitude": vi_do,
                "longitude": kinh_do,
                "start_date": self.cau_hinh_api["tu_ngay"],
                "end_date": self.cau_hinh_api["den_ngay"],
                "hourly": self.cau_hinh_api["bien_theo_gio"],
                "timezone": self.cau_hinh_api["mui_gio"],
            }
            try:
                r = requests.get(
                    self.cau_hinh_api["url"],
                    params=params,
                    timeout=self.cau_hinh_api.get("timeout_giay", 30),
                )
                r.raise_for_status()
                du_lieu = r.json()
            except requests.RequestException as loi:
                raise LoiNapDuLieuError(
                    f"Loi goi Open-Meteo cho {self.thanh_pho}: {loi}"
                ) from loi

            self.duong_dan.parent.mkdir(parents=True, exist_ok=True)
            with self.duong_dan.open("w", encoding="utf-8") as f:
                json.dump(du_lieu, f, ensure_ascii=False)
            nhat_ky.info("Da luu du lieu thoi tiet vao %s", self.duong_dan)

        return self.nap()

    def nap(self) -> pd.DataFrame:
        """Doc tep JSON Open-Meteo tu o cung thanh DataFrame.

        Tham so:
            Khong co.

        Tra ve:
            Bang DataFrame du lieu thoi tiet theo gio.

        Ngoai le:
            LoiNapDuLieuError: khi tep khong ton tai hoac sai cau truc.
        """
        if not self.duong_dan.exists():
            raise LoiNapDuLieuError(f"Khong tim thay tep thoi tiet: {self.duong_dan}")
        try:
            with self.duong_dan.open("r", encoding="utf-8") as f:
                du_lieu = json.load(f)
            df = pd.DataFrame(du_lieu["hourly"])
            if self.thanh_pho:
                df["thanh_pho"] = self.thanh_pho
            nhat_ky.info("Da nap %d dong thoi tiet tu %s", len(df), self.duong_dan)
            return df
        except Exception as loi:
            raise LoiNapDuLieuError(f"Loi doc {self.duong_dan}: {loi}") from loi


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Ham cong khai nap mot tep du lieu (CSV, JSON OpenAQ hoac JSON Open-Meteo).

    Tham so:
        duong_dan: duong dan tuong doi toi tep du lieu trong du an.

    Tra ve:
        Bang DataFrame doc duoc tu tep.

    Ngoai le:
        LoiNapDuLieuError: khi tep khong ton tai, sai cau truc hoac dinh dang khong ho tro.
    """
    tep = Path(duong_dan)
    if not tep.is_file():
        raise LoiNapDuLieuError(f"Khong tim thay tep du lieu: {tep}")

    duoi = tep.suffix.lower()
    if duoi == ".csv":
        return TrinhNapCSV(tep).nap()

    if duoi == ".json":
        try:
            with tep.open("r", encoding="utf-8") as f:
                du_lieu = json.load(f)
        except Exception as loi:
            raise LoiNapDuLieuError(f"Loi doc JSON {tep}: {loi}") from loi

        # Nhan dien Open-Meteo qua khoa 'hourly' thay vi phu thuoc ten tep
        if isinstance(du_lieu, dict) and "hourly" in du_lieu:
            return TrinhNapThoiTiet(tep).nap()
        return TrinhNapOpenAQ(tep).nap()

    raise LoiNapDuLieuError(f"Khong ho tro dinh dang tep: {tep}")


def nap_tat_ca_nguon(
    cau_hinh: dict[str, Any], cho_phep_tai_api: bool = False
) -> dict[str, pd.DataFrame]:
    """Nap (hoac tai lan dau) du 3 nguon: danh sach tram, PM2.5 2022-2024 va thoi tiet.

    Tham so:
        cau_hinh: tu dien doc tu cau_hinh.yaml.
        cho_phep_tai_api: bat True chi khi tai du lieu lan dau ve data/raw/.

    Tra ve:
        Tu dien gom 3 DataFrame: 'tram', 'pm25', 'thoi_tiet'.

    Ngoai le:
        LoiNapDuLieuError: khi thieu tep cache hoac goi API that bai.
    """
    thu_muc_raw = Path(cau_hinh["duong_dan"]["raw"])
    ch_aq = cau_hinh["api_openaq"]
    ch_meteo = cau_hinh["api_open_meteo"]

    # 1. Danh sach tram
    trinh_tram = TrinhNapOpenAQ(
        cau_hinh["duong_dan"]["danh_sach_tram"],
        cau_hinh_api=ch_aq,
        cho_phep_tai_api=cho_phep_tai_api,
    )
    df_tram = trinh_tram.tai_danh_sach_tram(cau_hinh["duong_dan"]["danh_sach_tram"])

    # 2. PM2.5 theo gio (2 tram x 3 nam = 6 tep JSON)
    ds_bang_pm25 = []
    for ten_tp, cam_bien_id in ch_aq["cam_bien"].items():
        for nam in ch_aq["cac_nam"]:
            tep_pm25 = thu_muc_raw / f"pm25_{ten_tp}_{nam}.json"
            trinh_pm25 = TrinhNapOpenAQ(
                tep_pm25,
                cau_hinh_api=ch_aq,
                cam_bien_id=cam_bien_id,
                cho_phep_tai_api=cho_phep_tai_api,
            )
            ds_bang_pm25.append(trinh_pm25.tai_mot_nam(cam_bien_id, nam))
    df_pm25 = pd.concat(ds_bang_pm25, ignore_index=True)

    # 3. Thoi tiet gio va mua (2 tep JSON)
    ds_bang_tt = []
    for thanh_pho, (vi_do, kinh_do) in ch_meteo["toa_do"].items():
        ten_tep = thanh_pho.lower().replace(" ", "_").replace(".", "")
        tep_tt = thu_muc_raw / f"thoi_tiet_{ten_tep}.json"
        trinh_tt = TrinhNapThoiTiet(
            tep_tt,
            thanh_pho=thanh_pho,
            cau_hinh_api=ch_meteo,
            cho_phep_tai_api=cho_phep_tai_api,
        )
        ds_bang_tt.append(trinh_tt.tai_neu_chua_co(vi_do, kinh_do))
    df_thoi_tiet = pd.concat(ds_bang_tt, ignore_index=True)

    return {"tram": df_tram, "pm25": df_pm25, "thoi_tiet": df_thoi_tiet}