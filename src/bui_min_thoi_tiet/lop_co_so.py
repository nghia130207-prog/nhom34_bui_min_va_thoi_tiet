from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd


class LoiDuAnError(Exception):
    """Ngoai le goc cho toan bo du an bui min PM2.5 va thoi tiet.

    Tham so:
        Ke thua truc tiep tu Exception.

    Tra ve:
        Khong co.

    Ngoai le:
        Duoc ke thua boi cac ngoai le cu the trong toan du an.
    """


class LoiNapDuLieuError(LoiDuAnError):
    """Ngoai le xay ra khi doc tep hoac goi API nap du lieu that bai.

    Tham so:
        Ke thua truc tiep tu LoiDuAnError.

    Tra ve:
        Khong co.

    Ngoai le:
        Phat ra khi thieu tep, sai dinh dang, loi JSON hoac loi goi API.
    """


class ThieuCotError(LoiDuAnError):
    """Ngoai le xay ra khi bang du lieu thieu cot bat buoc.

    Tham so:
        Ke thua truc tiep tu LoiDuAnError.

    Tra ve:
        Khong co.

    Ngoai le:
        Phat ra trong khau lam sach hoac phan tich khi thieu ten cot can thiet.
    """


class TrinhNapDuLieu(ABC):
    """Lop truu tuong dinh nghia khuon chung cho cac trinh nap du lieu.

    Tham so:
        duong_dan: duong dan toi tep hoac thu muc du lieu dau vao.

    Tra ve:
        Khong co (lop truu tuong khong khoi tao truc tiep).

    Ngoai le:
        Khong co.
    """

    def __init__(self, duong_dan: str | Path) -> None:
        """Khoi tao trinh nap voi duong dan tep hoac thu muc du lieu.

        Tham so:
            duong_dan: chuoi hoac doi tuong Path tro toi nguon du lieu.

        Tra ve:
            Khong co.

        Ngoai le:
            Khong co.
        """
        self._duong_dan = Path(duong_dan)

    @property
    def duong_dan(self) -> Path:
        """Tra ve duong dan tep hoac thu muc du lieu.

        Tham so:
            Khong co.

        Tra ve:
            Doi tuong Path cua nguon du lieu.

        Ngoai le:
            Khong co.
        """
        return self._duong_dan

    @abstractmethod
    def nap(self) -> pd.DataFrame:
        """Doc du lieu va tra ve bang pandas DataFrame.

        Tham so:
            Khong co.

        Tra ve:
            Bang pandas DataFrame chua du lieu da nap.

        Ngoai le:
            LoiNapDuLieuError: khi lop con gap loi doc tep hoac sai cau truc.
        """

    def __repr__(self) -> str:
        """Tra ve chuoi bieu dien ngan gon cua trinh nap du lieu.

        Tham so:
            Khong co.

        Tra ve:
            Chuoi mo ta ten lop va duong dan nguon du lieu.

        Ngoai le:
            Khong co.
        """
        return f"{self.__class__.__name__}(duong_dan='{self._duong_dan}')"
