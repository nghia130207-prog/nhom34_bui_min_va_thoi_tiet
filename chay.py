import argparse
import logging
import sys
from pathlib import Path
from typing import Callable

THU_MUC_GOC = Path(__file__).resolve().parent
THU_MUC_SRC = THU_MUC_GOC / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from bui_min_thoi_tiet.cau_hinh import CauHinhDuAn
from bui_min_thoi_tiet.lop_co_so import LoiDuAnError
from bui_min_thoi_tiet.nap import nap_tat_ca_nguon

CAC_GIAI_DOAN = ("nap", "lam-sach", "phan-tich", "bieu-do", "tat-ca")
THU_MUC_KET_QUA_MAC_DINH = Path("ket_qua")
TEN_TEP_NHAT_KY = "nhat_ky.log"

nhat_ky = logging.getLogger("bui_min_thoi_tiet.chay")


def tao_bo_phan_tich_tham_so() -> argparse.ArgumentParser:
    """Tao bo phan tich tham so dong lenh cho pipeline."""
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
    """Cau hinh logging ghi dong thoi ra console va tep nhat_ky.log."""
    thu_muc_ket_qua.mkdir(parents=True, exist_ok=True)
    tep_log = thu_muc_ket_qua / TEN_TEP_NHAT_KY

    dinh_dang = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )
    bo_xu_ly_tep = logging.FileHandler(tep_log, encoding="utf-8")
    bo_xu_ly_tep.setFormatter(dinh_dang)

    bo_xu_ly_man_hinh = logging.StreamHandler()
    bo_xu_ly_man_hinh.setFormatter(dinh_dang)

    goc = logging.getLogger()
    goc.setLevel(logging.INFO)
    for handler in list(goc.handlers):
        goc.removeHandler(handler)
        handler.close()
    goc.addHandler(bo_xu_ly_tep)
    goc.addHandler(bo_xu_ly_man_hinh)

    return tep_log


def chay_nap(cau_hinh: CauHinhDuAn) -> None:
    """Chay giai doan nap du lieu offline tu data/raw/."""
    nhat_ky.info("Bat dau giai doan 'nap'...")
    du_lieu = nap_tat_ca_nguon(cau_hinh.thanh_dict(), cho_phep_tai_api=False)
    for ten_nguon, df in du_lieu.items():
        nhat_ky.info("Nguon '%s': %d dong, %d cot.", ten_nguon, len(df), len(df.columns))
    nhat_ky.info("Hoan tat giai doan 'nap'.")


def chay_lam_sach(cau_hinh: CauHinhDuAn) -> None:
    """Khung cho giai doan lam sach du lieu (TODO: tich hop lam_sach.py)."""
    _ = cau_hinh
    nhat_ky.warning(
        "Giai doan 'lam-sach' chua duoc trien khai (cho mo-dun lam_sach.py)."
    )


def chay_phan_tich(cau_hinh: CauHinhDuAn) -> None:
    """Khung cho giai doan phan tich thong ke (TODO: tich hop phan_tich.py)."""
    _ = cau_hinh
    nhat_ky.warning(
        "Giai doan 'phan-tich' chua duoc trien khai (cho mo-dun phan_tich.py)."
    )


def chay_bieu_do(cau_hinh: CauHinhDuAn) -> None:
    """Khung cho giai doan ve bieu do (TODO: tich hop bieu_do.py)."""
    _ = cau_hinh
    nhat_ky.warning(
        "Giai doan 'bieu-do' chua duoc trien khai (cho mo-dun bieu_do.py)."
    )


def main(argv: list[str] | None = None) -> int:
    """Diem vao chinh cua pipeline dong lenh."""
    args = tao_bo_phan_tich_tham_so().parse_args(argv)

    try:
        cau_hinh = CauHinhDuAn(args.cau_hinh)
    except LoiDuAnError as loi:
        thiet_lap_nhat_ky(THU_MUC_KET_QUA_MAC_DINH)
        nhat_ky.error("Khong doc duoc cau hinh '%s': %s", args.cau_hinh, loi)
        return 1

    tep_log = thiet_lap_nhat_ky(cau_hinh.thu_muc_ket_qua)
    nhat_ky.info(
        "Khoi chay pipeline | giai_doan=%s | cau_hinh=%s | log=%s",
        args.giai_doan,
        args.cau_hinh,
        tep_log,
    )

    bang_giai_doan: dict[str, Callable[[CauHinhDuAn], None]] = {
        "nap": chay_nap,
        "lam-sach": chay_lam_sach,
        "phan-tich": chay_phan_tich,
        "bieu-do": chay_bieu_do,
    }
    ds_can_chay = (
        tuple(bang_giai_doan.keys())
        if args.giai_doan == "tat-ca"
        else (args.giai_doan,)
    )

    try:
        for ten_gd in ds_can_chay:
            bang_giai_doan[ten_gd](cau_hinh)
    except LoiDuAnError as loi:
        nhat_ky.error("Pipeline dung do loi du an: %s", loi)
        return 1
    except Exception:
        nhat_ky.exception("Pipeline gap loi khong mong muon.")
        return 1

    nhat_ky.info("Pipeline ket thuc thanh cong.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

