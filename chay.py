import argparse
import json
import logging
import platform
import sys
import time
from datetime import datetime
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
TEN_TEP_TOM_TAT = "tom_tat.json"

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
    thong_ke_lam_sach: dict[str, int] | None = None,
    ket_qua: dict[str, object] | None = None,
    hinh: list[str] | None = None,
    bang: list[str] | None = None,
    thoi_gian_chay_giay: float = 0.0,
) -> Path:
    """Xuat tep ket_qua/tom_tat.json UTF-8 du 13 khoa cap ngoai theo muc 5.4.

    Tham so:
        cau_hinh: doi tuong CauHinhDuAn chua metadata nhom va duong dan ket_qua.
        so_dong_tho: tong so dong du lieu tho da nap (mac dinh 0).
        so_dong_sach: so dong sau lam sach (mac dinh 0, cho TV2).
        thong_ke_lam_sach: tu dien 4 khoa thong ke lam sach (cho TV2).
        ket_qua: tu dien chi so tra loi cau hoi phan tich (cho TV3).
        hinh: danh sach duong dan bieu do png da xuat (cho TV3).
        bang: danh sach duong dan bang csv da xuat (cho TV3).
        thoi_gian_chay_giay: tong thoi gian chay pipeline tinh bang giay.

    Tra ve:
        Duong dan toi tep tom_tat.json da ghi.

    Ngoai le:
        LoiCauHinhError: khi cau hinh thieu khoa nhom, thanh_vien hoac cau_hoi.
        OSError: khi khong tao duoc thu muc hoac khong ghi duoc tep JSON.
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
            dict(thong_ke_lam_sach)
            if thong_ke_lam_sach is not None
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
        json.dump(noi_dung, f, ensure_ascii=False, indent=2)

    nhat_ky.info("Da xuat tep tom tat tai %s", tep_tom_tat)
    return tep_tom_tat


def chay_nap(cau_hinh: CauHinhDuAn) -> int:
    """Chay giai doan nap du lieu offline tu data/raw/.

    Tham so:
        cau_hinh: doi tuong CauHinhDuAn da kiem tra hop le.

    Tra ve:
        Tong so dong du lieu tho da nap tu cac nguon.

    Ngoai le:
        LoiNapDuLieuError: khi thieu tep cache hoac tep du lieu khong doc duoc.
    """
    thoi_diem_bat_dau = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    nhat_ky.info("Bat dau giai doan 'nap' luc %s.", thoi_diem_bat_dau)

    du_lieu = nap_tat_ca_nguon(cau_hinh.thanh_dict(), cho_phep_tai_api=False)
    tong_dong = 0
    for ten_nguon, df in du_lieu.items():
        so_dong = len(df)
        tong_dong += so_dong
        nhat_ky.info(
            "Nguon '%s': %d dong, %d cot.", ten_nguon, so_dong, len(df.columns)
        )

    ghi_log_giai_doan(
        ten_giai_doan="nap",
        thoi_diem_bat_dau=thoi_diem_bat_dau,
        dong_vao=tong_dong,
        dong_ra=tong_dong,
        dong_loai=0,
        ly_do="Khong loai dong o giai doan nap du lieu tho.",
    )
    return tong_dong


def chay_lam_sach(cau_hinh: CauHinhDuAn) -> int:
    """Khung cho giai doan lam sach du lieu (cho tich hop lam_sach.py).

    Tham so:
        cau_hinh: doi tuong CauHinhDuAn da kiem tra hop le.

    Tra ve:
        So dong du lieu sau lam sach (tam thoi 0 khi chua trien khai).

    Ngoai le:
        Khong co.
    """
    _ = cau_hinh
    thoi_diem_bat_dau = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    nhat_ky.info("Bat dau giai doan 'lam-sach' luc %s.", thoi_diem_bat_dau)
    nhat_ky.warning(
        "Giai doan 'lam-sach' chua duoc trien khai (cho mo-dun lam_sach.py)."
    )
    ghi_log_giai_doan(
        ten_giai_doan="lam-sach",
        thoi_diem_bat_dau=thoi_diem_bat_dau,
        dong_vao=0,
        dong_ra=0,
        dong_loai=0,
        ly_do="Chua trien khai mo-dun lam_sach.py.",
    )
    return 0


def chay_phan_tich(cau_hinh: CauHinhDuAn) -> int:
    """Khung cho giai doan phan tich thong ke (cho tich hop phan_tich.py).

    Tham so:
        cau_hinh: doi tuong CauHinhDuAn da kiem tra hop le.

    Tra ve:
        So dong ket qua phan tich (tam thoi 0 khi chua trien khai).

    Ngoai le:
        Khong co.
    """
    _ = cau_hinh
    thoi_diem_bat_dau = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    nhat_ky.info("Bat dau giai doan 'phan-tich' luc %s.", thoi_diem_bat_dau)
    nhat_ky.warning(
        "Giai doan 'phan-tich' chua duoc trien khai (cho mo-dun phan_tich.py)."
    )
    ghi_log_giai_doan(
        ten_giai_doan="phan-tich",
        thoi_diem_bat_dau=thoi_diem_bat_dau,
        dong_vao=0,
        dong_ra=0,
        dong_loai=0,
        ly_do="Chua trien khai mo-dun phan_tich.py.",
    )
    return 0


def chay_bieu_do(cau_hinh: CauHinhDuAn) -> int:
    """Khung cho giai doan ve bieu do (cho tich hop bieu_do.py).

    Tham so:
        cau_hinh: doi tuong CauHinhDuAn da kiem tra hop le.

    Tra ve:
        So bieu do da xuat (tam thoi 0 khi chua trien khai).

    Ngoai le:
        Khong co.
    """
    _ = cau_hinh
    thoi_diem_bat_dau = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    nhat_ky.info("Bat dau giai doan 'bieu-do' luc %s.", thoi_diem_bat_dau)
    nhat_ky.warning(
        "Giai doan 'bieu-do' chua duoc trien khai (cho mo-dun bieu_do.py)."
    )
    ghi_log_giai_doan(
        ten_giai_doan="bieu-do",
        thoi_diem_bat_dau=thoi_diem_bat_dau,
        dong_vao=0,
        dong_ra=0,
        dong_loai=0,
        ly_do="Chua trien khai mo-dun bieu_do.py.",
    )
    return 0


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

    bang_giai_doan: dict[str, Callable[[CauHinhDuAn], int]] = {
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

    so_dong_tho = 0
    so_dong_sach = 0
    try:
        for ten_gd in ds_can_chay:
            ket_qua_gd = bang_giai_doan[ten_gd](cau_hinh)
            if ten_gd == "nap":
                so_dong_tho = ket_qua_gd
            elif ten_gd == "lam-sach":
                so_dong_sach = ket_qua_gd
            print(f"[xong] {ten_gd}")

        thoi_gian_chay = time.perf_counter() - bat_dau_dong_ho
        if args.giai_doan == "tat-ca":
            xuat_tom_tat(
                cau_hinh=cau_hinh,
                so_dong_tho=so_dong_tho,
                so_dong_sach=so_dong_sach,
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
