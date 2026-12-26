import argparse
import json
import logging
import platform
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

THU_MUC_GOC = Path(__file__).resolve().parent
THU_MUC_SRC = THU_MUC_GOC / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from bui_min_thoi_tiet.bieu_do import ve_bieu_do
from bui_min_thoi_tiet.cau_hinh import CauHinhDuAn
from bui_min_thoi_tiet.lam_sach import ghep_nguon, lam_sach, thong_ke_lam_sach
from bui_min_thoi_tiet.lop_co_so import LoiDuAnError, LoiNapDuLieuError
from bui_min_thoi_tiet.nap import nap_tat_ca_nguon
from bui_min_thoi_tiet.phan_tich import tong_hop, tra_loi_cau_hoi

CAC_GIAI_DOAN = ("nap", "lam-sach", "phan-tich", "bieu-do", "tat-ca")
THU_MUC_KET_QUA_MAC_DINH = Path("ket_qua")
TEN_TEP_NHAT_KY = "nhat_ky.log"
TEN_TEP_TOM_TAT = "tom_tat.json"
TEN_TEP_TRUNG_GIAN = {
    "tram": "tram_tho.csv",
    "pm25": "pm25_tho.csv",
    "thoi_tiet": "thoi_tiet_tho.csv",
}
TEN_TEP_GHEP = "du_lieu_ghep.csv"
TEN_TEP_SACH = "du_lieu_sach.csv"
THU_MUC_BANG = "bang"
THU_MUC_HINH = "hinh"
CAC_BANG_TONG_HOP: tuple[tuple[str, list[str]], ...] = (
    ("b1_tong_hop_theo_thanh_pho.csv", ["thanh_pho"]),
    ("b2_tong_hop_theo_dieu_kien.csv", ["thanh_pho", "dieu_kien"]),
    (
        "b3_tong_hop_theo_mua_va_dieu_kien.csv",
        ["thanh_pho", "mua_trong_nam", "dieu_kien"],
    ),
)

nhat_ky = logging.getLogger("bui_min_thoi_tiet.chay")


def tao_bo_phan_tich_tham_so() -> argparse.ArgumentParser:
    """Tao bo phan tich tham so dong lenh cho pipeline.

    Tham so:
        Khong co.

    Tra ve:
        Doi tuong argparse.ArgumentParser da khai bao --giai-doan va --cau-hinh.

    Ngoai le:
        Khong co.
    """
    parser = argparse.ArgumentParser(
        description="Pipeline phan tich bui min PM2.5 va thoi tiet."
    )
    parser.add_argument(
        "--giai-doan",
        choices=CAC_GIAI_DOAN,
        default="tat-ca",
        help="Chon giai doan can chay: nap, lam-sach, phan-tich, bieu-do, tat-ca.",
    )
    parser.add_argument(
        "--cau-hinh",
        type=Path,
        default=Path("cau_hinh.yaml"),
        help="Duong dan toi tep cau hinh YAML (mac dinh: cau_hinh.yaml).",
    )
    return parser


def thiet_lap_nhat_ky(thu_muc_ket_qua: Path = THU_MUC_KET_QUA_MAC_DINH) -> Path:
    """Cau hinh logging ghi chi tiet lan chay gan nhat vao tep nhat_ky.log.

    Tham so:
        thu_muc_ket_qua: thu muc chua tep nhat_ky.log.

    Tra ve:
        Duong dan toi tep nhat_ky.log da cau hinh.

    Ngoai le:
        OSError: khi khong tao duoc thu muc hoac khong mo duoc tep log.
    """
    thu_muc_ket_qua.mkdir(parents=True, exist_ok=True)
    tep_log = thu_muc_ket_qua / TEN_TEP_NHAT_KY

    dinh_dang = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )
    bo_xu_ly_tep = logging.FileHandler(tep_log, mode="w", encoding="utf-8")
    bo_xu_ly_tep.setFormatter(dinh_dang)

    goc = logging.getLogger()
    goc.setLevel(logging.INFO)
    for handler in list(goc.handlers):
        goc.removeHandler(handler)
        handler.close()
    goc.addHandler(bo_xu_ly_tep)

    return tep_log


def ghi_log_giai_doan(
    ten_giai_doan: str,
    thoi_diem_bat_dau: str,
    dong_vao: int,
    dong_ra: int,
    dong_loai: int,
    ly_do: str,
) -> None:
    """Ghi dong tong ket chi tiet cua mot giai doan vao nhat_ky.log.

    Tham so:
        ten_giai_doan: ten moc giai doan (nap, lam-sach, phan-tich, bieu-do).
        thoi_diem_bat_dau: moc thoi gian bat dau giai doan theo dinh dang chuan.
        dong_vao: so dong du lieu dau vao.
        dong_ra: so dong du lieu dau ra.
        dong_loai: so dong du lieu bi loai.
        ly_do: giai thich ngan gon ve so dong bi loai hoac trang thai giai doan.

    Tra ve:
        Khong co.

    Ngoai le:
        Khong co.
    """
    nhat_ky.info(
        "Giai doan '%s' | bat_dau=%s | dong_vao=%d | dong_ra=%d | "
        "dong_loai=%d | ly_do=%s",
        ten_giai_doan,
        thoi_diem_bat_dau,
        dong_vao,
        dong_ra,
        dong_loai,
        ly_do,
    )


def lap_danh_sach_nguon(cau_hinh: CauHinhDuAn) -> list[dict[str, str]]:
    """Lap danh sach mo ta cac nguon du lieu tho tu cau hinh.

    Tham so:
        cau_hinh: doi tuong CauHinhDuAn da kiem tra hop le.

    Tra ve:
        Danh sach tu dien gom cac khoa ten, loai, duong_dan (dung dau /).

    Ngoai le:
        LoiCauHinhError: khi cau hinh thieu khoa can thiet.
    """
    thu_muc_raw = cau_hinh.thu_muc_raw
    ch_aq = cau_hinh.api_openaq
    ch_meteo = cau_hinh.api_open_meteo

    nguon: list[dict[str, str]] = [
        {
            "ten": "danh sach tram quan trac",
            "loai": "csv",
            "duong_dan": cau_hinh.tep_danh_sach_tram.as_posix(),
        }
    ]
    for ten_tp in ch_aq["cam_bien"]:
        for nam in ch_aq["cac_nam"]:
            tep_pm25 = thu_muc_raw / f"pm25_{ten_tp}_{nam}.json"
            nguon.append(
                {
                    "ten": f"PM2.5 {ten_tp} {nam}",
                    "loai": "json",
                    "duong_dan": tep_pm25.as_posix(),
                }
            )
    for thanh_pho in ch_meteo["toa_do"]:
        ten_tep = thanh_pho.lower().replace(" ", "_").replace(".", "")
        tep_tt = thu_muc_raw / f"thoi_tiet_{ten_tep}.json"
        nguon.append(
            {
                "ten": f"thoi tiet {thanh_pho}",
                "loai": "json",
                "duong_dan": tep_tt.as_posix(),
            }
        )
    return nguon


def xuat_tom_tat(
    cau_hinh: CauHinhDuAn,
    so_dong_tho: int = 0,
    so_dong_sach: int = 0,
    thong_ke_lam_sach_kq: dict[str, int] | None = None,
    ket_qua: dict[str, object] | None = None,
    hinh: list[str] | None = None,
    bang: list[str] | None = None,
    thoi_gian_chay_giay: float = 0.0,
) -> Path:
    """Xuat tep ket_qua/tom_tat.json UTF-8 du 13 khoa cap ngoai theo muc 5.4.

    Tham so:
        cau_hinh: doi tuong CauHinhDuAn chua metadata nhom va duong dan ket_qua.
        so_dong_tho: so dong du lieu tho sau ghep dua vao lam sach.
        so_dong_sach: so dong sau khi lam sach du lieu.
        thong_ke_lam_sach_kq: tu dien 4 khoa thong ke lam sach tu lam_sach.py.
        ket_qua: tu dien chi so tra loi cau hoi phan tich.
        hinh: danh sach duong dan bieu do png da xuat.
        bang: danh sach duong dan bang csv da xuat.
        thoi_gian_chay_giay: tong thoi gian chay pipeline tinh bang giay.

    Tra ve:
        Duong dan toi tep tom_tat.json da ghi.

    Ngoai le:
        LoiCauHinhError: khi cau hinh thieu khoa nhom, thanh_vien hoac cau_hoi.
        OSError: khi khong tao duoc thu muc hoac khong ghi duoc tep JSON.
        ValueError: khi du lieu chua gia tri khong hop le trong JSON (NaN/Infinity).
    """
    thu_muc_ket_qua = cau_hinh.thu_muc_ket_qua
    thu_muc_ket_qua.mkdir(parents=True, exist_ok=True)
    tep_tom_tat = thu_muc_ket_qua / TEN_TEP_TOM_TAT

    thong_ke_mac_dinh = {
        "gia_tri_thieu": 0,
        "ban_ghi_trung": 0,
        "kieu_sai": 0,
        "danh_muc_chuan_hoa": 0,
    }
    noi_dung = {
        "nhom": str(cau_hinh["nhom"]),
        "thanh_vien": list(cau_hinh["thanh_vien"]),
        "cau_hoi": str(cau_hinh["cau_hoi"]),
        "nguon_du_lieu": lap_danh_sach_nguon(cau_hinh),
        "so_dong_tho": int(so_dong_tho),
        "so_dong_sach": int(so_dong_sach),
        "thong_ke_lam_sach": (
            dict(thong_ke_lam_sach_kq)
            if thong_ke_lam_sach_kq is not None
            else thong_ke_mac_dinh
        ),
        "ket_qua": dict(ket_qua) if ket_qua is not None else {},
        "hinh": list(hinh) if hinh is not None else [],
        "bang": list(bang) if bang is not None else [],
        "seed": cau_hinh.seed,
        "phien_ban_python": platform.python_version(),
        "thoi_gian_chay_giay": round(float(thoi_gian_chay_giay), 2),
    }

    with tep_tom_tat.open("w", encoding="utf-8") as f:
        json.dump(noi_dung, f, ensure_ascii=False, indent=2, allow_nan=False)

    nhat_ky.info("Da xuat tep tom tat tai %s", tep_tom_tat)
    return tep_tom_tat


def _doc_du_lieu_trung_gian(cau_hinh: CauHinhDuAn) -> dict[str, pd.DataFrame]:
    """Doc 3 bang du lieu trung gian tu data/interim/ de chay le giai doan.

    Tham so:
        cau_hinh: doi tuong CauHinhDuAn chua duong dan thu muc interim.

    Tra ve:
        Tu dien gom 3 DataFrame: 'tram', 'pm25', 'thoi_tiet'.

    Ngoai le:
        LoiNapDuLieuError: khi thieu bat ky tep trung gian nao trong data/interim/.
    """
    thu_muc_interim = cau_hinh.thu_muc_interim
    du_lieu: dict[str, pd.DataFrame] = {}
    for khoa, ten_tep in TEN_TEP_TRUNG_GIAN.items():
        duong_dan = thu_muc_interim / ten_tep
        if not duong_dan.is_file():
            raise LoiNapDuLieuError(
                f"Khong tim thay tep trung gian '{duong_dan}'. "
                "Hay chay 'python chay.py --giai-doan nap' truoc."
            )
        du_lieu[khoa] = pd.read_csv(duong_dan, encoding="utf-8", low_memory=False)
        nhat_ky.info(
            "Da doc tep trung gian %s (%d dong).", duong_dan, len(du_lieu[khoa])
        )
    return du_lieu


def _doc_du_lieu_sach(cau_hinh: CauHinhDuAn) -> pd.DataFrame:
    """Doc bang du lieu sach tu data/processed/ de chay le giai doan.

    Tham so:
        cau_hinh: doi tuong CauHinhDuAn chua duong dan thu muc processed.

    Tra ve:
        Bang DataFrame du lieu sach voi cot thoi_diem kieu datetime.

    Ngoai le:
        LoiNapDuLieuError: khi khong tim thay tep du lieu sach trong data/processed/.
    """
    duong_dan = cau_hinh.thu_muc_processed / TEN_TEP_SACH
    if not duong_dan.is_file():
        raise LoiNapDuLieuError(
            f"Khong tim thay tep du lieu sach '{duong_dan}'. "
            "Hay chay 'python chay.py --giai-doan lam-sach' truoc."
        )
    df = pd.read_csv(duong_dan, parse_dates=["thoi_diem"], encoding="utf-8")
    nhat_ky.info("Da doc tep du lieu sach %s (%d dong).", duong_dan, len(df))
    return df


def chay_nap(cau_hinh: CauHinhDuAn) -> dict[str, pd.DataFrame]:
    """Chay giai doan nap du lieu offline tu data/raw/ va luu vao data/interim/.

    Tham so:
        cau_hinh: doi tuong CauHinhDuAn da kiem tra hop le.

    Tra ve:
        Tu dien gom 3 DataFrame da nap: 'tram', 'pm25', 'thoi_tiet'.

    Ngoai le:
        LoiNapDuLieuError: khi thieu tep cache hoac tep du lieu khong doc duoc.
        OSError: khi khong tao duoc thu muc interim hoac khong ghi duoc tep CSV.
    """
    thoi_diem_bat_dau = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    nhat_ky.info("Bat dau giai doan 'nap' luc %s.", thoi_diem_bat_dau)

    du_lieu = nap_tat_ca_nguon(cau_hinh.thanh_dict(), cho_phep_tai_api=False)
    thu_muc_interim = cau_hinh.thu_muc_interim
    thu_muc_interim.mkdir(parents=True, exist_ok=True)

    tong_dong = 0
    for ten_nguon, df in du_lieu.items():
        so_dong = len(df)
        tong_dong += so_dong
        tep_ra = thu_muc_interim / TEN_TEP_TRUNG_GIAN[ten_nguon]
        df.to_csv(tep_ra, index=False, encoding="utf-8")
        nhat_ky.info(
            "Nguon '%s': %d dong, %d cot -> da luu %s.",
            ten_nguon,
            so_dong,
            len(df.columns),
            tep_ra,
        )

    ghi_log_giai_doan(
        ten_giai_doan="nap",
        thoi_diem_bat_dau=thoi_diem_bat_dau,
        dong_vao=tong_dong,
        dong_ra=tong_dong,
        dong_loai=0,
        ly_do="Khong loai dong o giai doan nap du lieu tho.",
    )
    return du_lieu


def chay_lam_sach(
    cau_hinh: CauHinhDuAn,
    du_lieu_tho: dict[str, pd.DataFrame] | None = None,
) -> tuple[pd.DataFrame, dict[str, int], int]:
    """Ghep 3 nguon, lam sach ve 10 cot chuan va luu ra data/processed/.

    Tham so:
        cau_hinh: doi tuong CauHinhDuAn da kiem tra hop le.
        du_lieu_tho: tu dien 3 bang tho tu buoc nap; neu None se doc tu data/interim/.

    Tra ve:
        Bo ba (df_sach, thong_ke_lam_sach, so_dong_tho_sau_ghep).

    Ngoai le:
        LoiNapDuLieuError: khi chay le ma thieu tep trung gian trong data/interim/.
        LoiDuAnError: khi du lieu vi pham quy tac ghep nguon hoac lam sach.
        OSError: khi khong ghi duoc tep interim/processed.
    """
    thoi_diem_bat_dau = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    nhat_ky.info("Bat dau giai doan 'lam-sach' luc %s.", thoi_diem_bat_dau)

    du_lieu = (
        du_lieu_tho if du_lieu_tho is not None else _doc_du_lieu_trung_gian(cau_hinh)
    )
    df_ghep = ghep_nguon(
        du_lieu["pm25"],
        du_lieu["tram"],
        du_lieu["thoi_tiet"],
        cau_hinh=cau_hinh,
    )
    thu_muc_interim = cau_hinh.thu_muc_interim
    thu_muc_interim.mkdir(parents=True, exist_ok=True)
    tep_ghep = thu_muc_interim / TEN_TEP_GHEP
    df_ghep.to_csv(tep_ghep, index=False, encoding="utf-8")

    df_sach = lam_sach(df_ghep)
    thu_muc_processed = cau_hinh.thu_muc_processed
    thu_muc_processed.mkdir(parents=True, exist_ok=True)
    tep_sach = thu_muc_processed / TEN_TEP_SACH
    df_sach.to_csv(tep_sach, index=False, encoding="utf-8")

    thong_ke = thong_ke_lam_sach(df_ghep, df_sach)
    so_dong_vao = len(df_ghep)
    so_dong_ra = len(df_sach)
    so_dong_loai = so_dong_vao - so_dong_ra
    nhat_ky.info(
        "Da luu bang ghep (%s: %d dong, %d cot) va bang sach (%s: %d dong, %d cot).",
        tep_ghep,
        so_dong_vao,
        len(df_ghep.columns),
        tep_sach,
        so_dong_ra,
        len(df_sach.columns),
    )
    ghi_log_giai_doan(
        ten_giai_doan="lam-sach",
        thoi_diem_bat_dau=thoi_diem_bat_dau,
        dong_vao=so_dong_vao,
        dong_ra=so_dong_ra,
        dong_loai=so_dong_loai,
        ly_do=(
            f"Loai {so_dong_loai} dong (gia_tri_thieu={thong_ke['gia_tri_thieu']}, "
            f"ban_ghi_trung={thong_ke['ban_ghi_trung']}, "
            f"kieu_sai={thong_ke['kieu_sai']}); "
            f"danh_muc_chuan_hoa={thong_ke['danh_muc_chuan_hoa']}."
        ),
    )
    return df_sach, thong_ke, so_dong_vao


def chay_phan_tich(
    cau_hinh: CauHinhDuAn,
    df_sach: pd.DataFrame | None = None,
) -> tuple[dict[str, object], list[str]]:
    """Tong hop cac bang ket qua CSV va tinh chi so tra loi cau hoi phan tich.

    Tham so:
        cau_hinh: doi tuong CauHinhDuAn da kiem tra hop le.
        df_sach: bang du lieu sach; neu None se doc tu data/processed/.

    Tra ve:
        Cap (ket_qua, ds_bang) gom tu dien chi so tra loi va danh sach duong dan CSV.

    Ngoai le:
        LoiNapDuLieuError: khi chay le ma thieu tep du lieu sach.
        LoiDuAnError: khi bang du lieu sach khong hop le.
        OSError: khi khong tao duoc thu muc ket_qua/bang hoac khong ghi duoc CSV.
    """
    thoi_diem_bat_dau = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    nhat_ky.info("Bat dau giai doan 'phan-tich' luc %s.", thoi_diem_bat_dau)

    df = df_sach if df_sach is not None else _doc_du_lieu_sach(cau_hinh)
    thu_muc_bang = cau_hinh.thu_muc_ket_qua / THU_MUC_BANG
    thu_muc_bang.mkdir(parents=True, exist_ok=True)

    ds_bang: list[str] = []
    tong_dong_bang = 0
    for ten_tep, cot_nhom in CAC_BANG_TONG_HOP:
        df_th = tong_hop(df, cot_nhom)
        duong_dan = thu_muc_bang / ten_tep
        df_th.to_csv(duong_dan, index=False, encoding="utf-8")
        ds_bang.append(duong_dan.as_posix())
        tong_dong_bang += len(df_th)
        nhat_ky.info(
            "Da xuat bang %s (%d dong, nhom theo %s).",
            duong_dan,
            len(df_th),
            cot_nhom,
        )

    ket_qua = tra_loi_cau_hoi(df)
    nhat_ky.info("Chi so tra loi cau hoi: %s", ket_qua)
    ghi_log_giai_doan(
        ten_giai_doan="phan-tich",
        thoi_diem_bat_dau=thoi_diem_bat_dau,
        dong_vao=len(df),
        dong_ra=tong_dong_bang,
        dong_loai=0,
        ly_do=(
            f"Xuat {len(ds_bang)} bang tong hop CSV va "
            f"{len(ket_qua)} chi so tra loi cau hoi."
        ),
    )
    return ket_qua, ds_bang


def chay_bieu_do(
    cau_hinh: CauHinhDuAn,
    df_sach: pd.DataFrame | None = None,
) -> list[str]:
    """Ve cac bieu do PNG (>= 150 dpi) va luu vao thu muc ket_qua/hinh/.

    Tham so:
        cau_hinh: doi tuong CauHinhDuAn da kiem tra hop le.
        df_sach: bang du lieu sach; neu None se doc tu data/processed/.

    Tra ve:
        Danh sach duong dan tuong doi (dang POSIX) toi cac tep PNG da luu.

    Ngoai le:
        LoiNapDuLieuError: khi chay le ma thieu tep du lieu sach.
        LoiDuAnError: khi bang du lieu sach khong hop le.
        OSError: khi khong tao duoc thu muc ket_qua/hinh hoac khong ghi duoc anh.
    """
    thoi_diem_bat_dau = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    nhat_ky.info("Bat dau giai doan 'bieu-do' luc %s.", thoi_diem_bat_dau)

    df = df_sach if df_sach is not None else _doc_du_lieu_sach(cau_hinh)
    thu_muc_hinh = cau_hinh.thu_muc_ket_qua / THU_MUC_HINH
    ds_tep = ve_bieu_do(df, thu_muc_hinh)
    ds_hinh = [tep.as_posix() for tep in ds_tep]
    nhat_ky.info("Da xuat %d bieu do: %s", len(ds_hinh), ds_hinh)

    ghi_log_giai_doan(
        ten_giai_doan="bieu-do",
        thoi_diem_bat_dau=thoi_diem_bat_dau,
        dong_vao=len(df),
        dong_ra=len(ds_hinh),
        dong_loai=0,
        ly_do=f"Xuat {len(ds_hinh)} bieu do PNG (>= 150 dpi) vao {thu_muc_hinh.as_posix()}.",
    )
    return ds_hinh


def main(argv: list[str] | None = None) -> int:
    """Diem vao chinh cua pipeline dong lenh.

    Tham so:
        argv: danh sach tham so dong lenh; truyen None de doc tu sys.argv.

    Tra ve:
        Ma thoat chuong trinh: 0 khi thanh cong, 1 khi xay ra loi.

    Ngoai le:
        Khong de ngoai le tran ra ngoai; moi loi duoc ghi log va bao ngan gon.
    """
    bat_dau_dong_ho = time.perf_counter()
    args = tao_bo_phan_tich_tham_so().parse_args(argv)

    try:
        cau_hinh = CauHinhDuAn(args.cau_hinh)
    except LoiDuAnError as loi:
        thiet_lap_nhat_ky(THU_MUC_KET_QUA_MAC_DINH)
        nhat_ky.error("Khong doc duoc cau hinh '%s': %s", args.cau_hinh, loi)
        print(
            f"[loi] Khong doc duoc cau hinh '{args.cau_hinh}': {loi}",
            file=sys.stderr,
        )
        return 1

    tep_log = thiet_lap_nhat_ky(cau_hinh.thu_muc_ket_qua)
    nhat_ky.info(
        "Khoi chay pipeline | giai_doan=%s | cau_hinh=%s | log=%s",
        args.giai_doan,
        args.cau_hinh,
        tep_log,
    )

    ds_can_chay = (
        ("nap", "lam-sach", "phan-tich", "bieu-do")
        if args.giai_doan == "tat-ca"
        else (args.giai_doan,)
    )

    trang_thai: dict[str, Any] = {
        "du_lieu_tho": None,
        "df_sach": None,
        "so_dong_tho": 0,
        "so_dong_sach": 0,
        "thong_ke_lam_sach": None,
        "ket_qua": None,
        "bang": None,
        "hinh": None,
    }
    try:
        for ten_gd in ds_can_chay:
            if ten_gd == "nap":
                du_lieu = chay_nap(cau_hinh)
                trang_thai["du_lieu_tho"] = du_lieu
                trang_thai["so_dong_tho"] = len(du_lieu["pm25"])
            elif ten_gd == "lam-sach":
                df_sach, thong_ke, so_dong_tho = chay_lam_sach(
                    cau_hinh, du_lieu_tho=trang_thai["du_lieu_tho"]
                )
                trang_thai["df_sach"] = df_sach
                trang_thai["so_dong_tho"] = so_dong_tho
                trang_thai["so_dong_sach"] = len(df_sach)
                trang_thai["thong_ke_lam_sach"] = thong_ke
            elif ten_gd == "phan-tich":
                ket_qua, ds_bang = chay_phan_tich(
                    cau_hinh, df_sach=trang_thai["df_sach"]
                )
                trang_thai["ket_qua"] = ket_qua
                trang_thai["bang"] = ds_bang
            elif ten_gd == "bieu-do":
                trang_thai["hinh"] = chay_bieu_do(
                    cau_hinh, df_sach=trang_thai["df_sach"]
                )
            print(f"[xong] {ten_gd}")

        thoi_gian_chay = time.perf_counter() - bat_dau_dong_ho
        if args.giai_doan == "tat-ca":
            xuat_tom_tat(
                cau_hinh=cau_hinh,
                so_dong_tho=trang_thai["so_dong_tho"],
                so_dong_sach=trang_thai["so_dong_sach"],
                thong_ke_lam_sach_kq=trang_thai["thong_ke_lam_sach"],
                ket_qua=trang_thai["ket_qua"],
                hinh=trang_thai["hinh"],
                bang=trang_thai["bang"],
                thoi_gian_chay_giay=thoi_gian_chay,
            )
    except LoiDuAnError as loi:
        nhat_ky.error("Pipeline dung do loi du an: %s", loi)
        print(f"[loi] {loi}", file=sys.stderr)
        return 1
    except Exception as loi:
        nhat_ky.exception("Pipeline gap loi khong mong muon.")
        print(f"[loi] Loi khong mong muon: {loi}", file=sys.stderr)
        return 1

    nhat_ky.info("Pipeline ket thuc thanh cong.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
