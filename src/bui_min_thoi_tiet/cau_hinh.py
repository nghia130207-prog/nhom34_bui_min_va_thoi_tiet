from copy import deepcopy
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

import yaml

from .lop_co_so import LoiDuAnError


class LoiCauHinhError(LoiDuAnError):
    """Ngoai le xay ra khi doc hoac kiem tra tep cau hinh that bai."""


class CauHinhDuAn:
    """Doc, kiem tra va cung cap tham so cau hinh cho toan bo du an."""

    _CAC_MUC_BAT_BUOC = ("duong_dan", "api_openaq", "api_open_meteo", "lam_sach", "seed")
    _CAC_KHOA_DUONG_DAN = ("raw", "interim", "processed", "ket_qua", "danh_sach_tram")

    def __init__(self, duong_dan: str | Path = "cau_hinh.yaml") -> None:
        """Khoi tao doi tuong cau hinh bang cach doc va kiem tra tep YAML.

        Tham so:
            duong_dan: duong dan toi tep cau_hinh.yaml.

        Tra ve:
            Khong co.

        Ngoai le:
            LoiCauHinhError: khi tep khong ton tai, sai cu phap YAML hoac thieu truong bat buoc.
        """
        self._duong_dan_tep = Path(duong_dan)
        self._du_lieu = self._doc_yaml()
        self._kiem_tra_cau_hinh()

    @classmethod
    def tu_tep_yaml(cls, duong_dan: str | Path = "cau_hinh.yaml") -> "CauHinhDuAn":
        """Tao doi tuong CauHinhDuAn tu duong dan tep YAML chi dinh.

        Tham so:
            duong_dan: duong dan toi tep cau hinh YAML.

        Tra ve:
            Thuc the CauHinhDuAn da duoc kiem tra hop le.

        Ngoai le:
            LoiCauHinhError: khi khong doc duoc tep hoac gia tri cau hinh khong hop le.
        """
        return cls(duong_dan=duong_dan)

    @staticmethod
    def la_duong_dan_tuong_doi(duong_dan: str | Path) -> bool:
        """Kiem tra duong dan co phai la duong dan tuong doi hop le hay khong.

        Tham so:
            duong_dan: chuoi hoac doi tuong Path can kiem tra.

        Tra ve:
            True neu duong dan khong rong va la duong dan tuong doi, nguoc lai False.
        """
        chuoi = str(duong_dan).strip()
        if not chuoi:
            return False
        if Path(chuoi).is_absolute():
            return False
        if PureWindowsPath(chuoi).is_absolute() or PurePosixPath(chuoi).is_absolute():
            return False
        return True

    def _doc_yaml(self) -> dict[str, Any]:
        if not self._duong_dan_tep.is_file():
            raise LoiCauHinhError(
                f"Khong tim thay tep cau hinh: {self._duong_dan_tep}"
            )
        try:
            with self._duong_dan_tep.open("r", encoding="utf-8") as f:
                noi_dung = yaml.safe_load(f)
        except yaml.YAMLError as loi:
            raise LoiCauHinhError(
                f"Loi cu phap YAML trong {self._duong_dan_tep}: {loi}"
            ) from loi
        except OSError as loi:
            raise LoiCauHinhError(
                f"Khong doc duoc tep {self._duong_dan_tep}: {loi}"
            ) from loi

        if not isinstance(noi_dung, dict):
            raise LoiCauHinhError(
                f"Noi dung tep {self._duong_dan_tep} phai la anh xa khoa-gia tri."
            )
        return noi_dung

    def _kiem_tra_cau_hinh(self) -> None:
        for muc in self._CAC_MUC_BAT_BUOC:
            if muc not in self._du_lieu:
                raise LoiCauHinhError(
                    f"Thieu muc bat buoc '{muc}' trong {self._duong_dan_tep}."
                )

        self._kiem_tra_duong_dan()
        self._kiem_tra_cac_nam()
        self._kiem_tra_nguong_loc()
        self._kiem_tra_seed()

    def _kiem_tra_duong_dan(self) -> None:
        muc_duong_dan = self._du_lieu.get("duong_dan")
        if not isinstance(muc_duong_dan, dict):
            raise LoiCauHinhError("Muc 'duong_dan' phai la mot tu dien.")

        for khoa in self._CAC_KHOA_DUONG_DAN:
            gia_tri = muc_duong_dan.get(khoa)
            if not isinstance(gia_tri, str) or not gia_tri.strip():
                raise LoiCauHinhError(
                    f"Thieu hoac sai kieu chuoi tai 'duong_dan.{khoa}'."
                )
            if not self.la_duong_dan_tuong_doi(gia_tri):
                raise LoiCauHinhError(
                    f"Duong dan 'duong_dan.{khoa}' phai la duong dan tuong doi: {gia_tri}"
                )

    def _kiem_tra_cac_nam(self) -> None:
        muc_openaq = self._du_lieu.get("api_openaq")
        if not isinstance(muc_openaq, dict):
            raise LoiCauHinhError("Muc 'api_openaq' phai la mot tu dien.")

        ds_nam = muc_openaq.get("cac_nam")
        if not isinstance(ds_nam, list) or not ds_nam:
            raise LoiCauHinhError("Muc 'api_openaq.cac_nam' phai la danh sach khong rong.")

        for nam in ds_nam:
            if isinstance(nam, bool) or not isinstance(nam, int) or nam <= 0:
                raise LoiCauHinhError(
                    f"Gia tri nam khong hop le trong 'api_openaq.cac_nam': {nam!r}"
                )

    def _kiem_tra_nguong_loc(self) -> None:
        muc_lam_sach = self._du_lieu.get("lam_sach")
        if not isinstance(muc_lam_sach, dict):
            raise LoiCauHinhError("Muc 'lam_sach' phai la mot tu dien.")

        pm25 = self._doc_so_duong(muc_lam_sach, "nguong_pm25_an_toan")
        gio_lang = self._doc_so_duong(muc_lam_sach, "nguong_gio_lang")
        gio_manh = self._doc_so_duong(muc_lam_sach, "nguong_gio_manh")

        if pm25 <= 0:
            raise LoiCauHinhError("Nguong 'lam_sach.nguong_pm25_an_toan' phai lon hon 0.")
        if gio_lang >= gio_manh:
            raise LoiCauHinhError(
                "Nguong 'nguong_gio_lang' phai nho hon 'nguong_gio_manh'."
            )

        chuan_hoa = muc_lam_sach.get("chuan_hoa_thanh_pho", {})
        if not isinstance(chuan_hoa, dict):
            raise LoiCauHinhError(
                "Muc 'lam_sach.chuan_hoa_thanh_pho' phai la mot tu dien."
            )

    @staticmethod
    def _doc_so_duong(muc: dict[str, Any], khoa: str) -> float:
        gia_tri = muc.get(khoa)
        if isinstance(gia_tri, bool) or not isinstance(gia_tri, (int, float)):
            raise LoiCauHinhError(f"Nguong 'lam_sach.{khoa}' phai la so hop le.")
        so = float(gia_tri)
        if so < 0:
            raise LoiCauHinhError(f"Nguong 'lam_sach.{khoa}' khong duoc am.")
        return so

    def _kiem_tra_seed(self) -> None:
        seed = self._du_lieu.get("seed")
        if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
            raise LoiCauHinhError(f"Gia tri 'seed' phai la so nguyen khong am: {seed!r}")

    @property
    def duong_dan_tep(self) -> Path:
        """Tra ve duong dan toi tep cau hinh YAML da doc.

        Tham so:
            Khong co.

        Tra ve:
            Doi tuong Path tro toi tep cau hinh.
        """
        return self._duong_dan_tep

    @property
    def duong_dan(self) -> dict[str, Path]:
        """Tra ve tu dien anh xa ten thu muc/tep sang doi tuong Path.

        Tham so:
            Khong co.

        Tra ve:
            Tu dien gom cac khoa trong muc `duong_dan` voi gia tri la Path.
        """
        return {k: Path(v) for k, v in self._du_lieu["duong_dan"].items()}

    @property
    def thu_muc_raw(self) -> Path:
        """Tra ve duong dan thu muc du lieu tho.

        Tham so:
            Khong co.

        Tra ve:
            Path cua thu muc raw.
        """
        return Path(self._du_lieu["duong_dan"]["raw"])

    @property
    def thu_muc_interim(self) -> Path:
        """Tra ve duong dan thu muc du lieu trung gian.

        Tham so:
            Khong co.

        Tra ve:
            Path cua thu muc interim.
        """
        return Path(self._du_lieu["duong_dan"]["interim"])

    @property
    def thu_muc_processed(self) -> Path:
        """Tra ve duong dan thu muc du lieu da lam sach.

        Tham so:
            Khong co.

        Tra ve:
            Path cua thu muc processed.
        """
        return Path(self._du_lieu["duong_dan"]["processed"])

    @property
    def thu_muc_ket_qua(self) -> Path:
        """Tra ve duong dan thu muc xuat ket qua.

        Tham so:
            Khong co.

        Tra ve:
            Path cua thu muc ket_qua.
        """
        return Path(self._du_lieu["duong_dan"]["ket_qua"])

    @property
    def tep_danh_sach_tram(self) -> Path:
        """Tra ve duong dan tep danh sach tram quan trac.

        Tham so:
            Khong co.

        Tra ve:
            Path cua tep CSV danh sach tram.
        """
        return Path(self._du_lieu["duong_dan"]["danh_sach_tram"])

    @property
    def cac_nam(self) -> list[int]:
        """Tra ve danh sach cac nam quan trac can thu thap va phan tich.

        Tham so:
            Khong co.

        Tra ve:
            Danh sach so nguyen cac nam (ban sao moi).
        """
        return list(self._du_lieu["api_openaq"]["cac_nam"])

    @property
    def nguong_pm25_an_toan(self) -> float:
        """Tra ve nguong PM2.5 an toan theo cau hinh (ug/m3).

        Tham so:
            Khong co.

        Tra ve:
            Gia tri so thuc cua nguong PM2.5 an toan.
        """
        return float(self._du_lieu["lam_sach"]["nguong_pm25_an_toan"])

    @property
    def nguong_gio_lang(self) -> float:
        """Tra ve nguong toc do gio lang dung trong loc va phan nhom.

        Tham so:
            Khong co.

        Tra ve:
            Gia tri so thuc cua nguong gio lang.
        """
        return float(self._du_lieu["lam_sach"]["nguong_gio_lang"])

    @property
    def nguong_gio_manh(self) -> float:
        """Tra ve nguong toc do gio manh dung trong loc va phan nhom.

        Tham so:
            Khong co.

        Tra ve:
            Gia tri so thuc cua nguong gio manh.
        """
        return float(self._du_lieu["lam_sach"]["nguong_gio_manh"])

    @property
    def chuan_hoa_thanh_pho(self) -> dict[str, str]:
        """Tra ve bang anh xa chuan hoa ten thanh pho.

        Tham so:
            Khong co.

        Tra ve:
            Tu dien anh xa ten goc sang ten chuan.
        """
        return dict(self._du_lieu["lam_sach"].get("chuan_hoa_thanh_pho", {}))

    @property
    def api_openaq(self) -> dict[str, Any]:
        """Tra ve ban sao cau hinh cho nguon API OpenAQ.

        Tham so:
            Khong co.

        Tra ve:
            Tu dien tham so trong muc `api_openaq`.
        """
        return deepcopy(self._du_lieu["api_openaq"])

    @property
    def api_open_meteo(self) -> dict[str, Any]:
        """Tra ve ban sao cau hinh cho nguon API Open-Meteo.

        Tham so:
            Khong co.

        Tra ve:
            Tu dien tham so trong muc `api_open_meteo`.
        """
        return deepcopy(self._du_lieu["api_open_meteo"])

    @property
    def seed(self) -> int:
        """Tra ve gia tri seed co dinh dung cho tinh tai lap.

        Tham so:
            Khong co.

        Tra ve:
            So nguyen seed.
        """
        return int(self._du_lieu["seed"])

    def lay_duong_dan(self, ten_muc: str) -> Path:
        """Lay doi tuong Path theo ten khoa trong muc `duong_dan`.

        Tham so:
            ten_muc: ten khoa can lay (vi du: 'raw', 'ket_qua').

        Tra ve:
            Doi tuong Path tuong ung.

        Ngoai le:
            LoiCauHinhError: khi `ten_muc` khong ton tai trong `duong_dan`.
        """
        muc_duong_dan = self._du_lieu["duong_dan"]
        if ten_muc not in muc_duong_dan:
            raise LoiCauHinhError(f"Khong tim thay duong dan '{ten_muc}' trong cau hinh.")
        return Path(muc_duong_dan[ten_muc])

    def thanh_dict(self) -> dict[str, Any]:
        """Tra ve ban sao sau cua toan bo cau hinh duoi dang tu dien.

        Tham so:
            Khong co.

        Tra ve:
            Tu dien chua toan bo du lieu cau hinh.
        """
        return deepcopy(self._du_lieu)

    def __getitem__(self, khoa: str) -> Any:
        """Truy cap nhanh mot muc cau hinh theo ten khoa nhu tu dien.

        Tham so:
            khoa: ten muc o cap cao nhat trong cau_hinh.yaml.

        Tra ve:
            Gia tri tuong ung voi khoa trong cau hinh.

        Ngoai le:
            LoiCauHinhError: khi khoa khong ton tai trong cau hinh.
        """
        if khoa not in self._du_lieu:
            raise LoiCauHinhError(f"Khong ton tai muc '{khoa}' trong cau hinh.")
        return deepcopy(self._du_lieu[khoa])

    def __eq__(self, khac: object) -> bool:
        """So sanh hai doi tuong CauHinhDuAn dua tren noi dung cau hinh.

        Tham so:
            khac: doi tuong can so sanh.

        Tra ve:
            True neu cung la CauHinhDuAn va co du lieu cau hinh bang nhau.
        """
        if not isinstance(khac, CauHinhDuAn):
            return NotImplemented
        return self._du_lieu == khac._du_lieu

    def __repr__(self) -> str:
        """Tra ve chuoi bieu dien ngan gon cua doi tuong CauHinhDuAn.

        Tham so:
            Khong co.

        Tra ve:
            Chuoi mo ta tep cau hinh, cac nam va seed.
        """
        return (
            f"CauHinhDuAn(duong_dan='{self._duong_dan_tep}', "
            f"cac_nam={self.cac_nam}, seed={self.seed})"
        )

