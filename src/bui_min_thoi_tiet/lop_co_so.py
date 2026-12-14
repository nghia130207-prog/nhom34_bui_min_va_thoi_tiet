from abc import ABC, abstractmethod
from pathlib import Path
import pandas as pd


class LoiDuAnError(Exception):
    """Ngoai le goc cho toan bo du an."""


class LoiNapDuLieuError(LoiDuAnError):
    """Ngoai le xay ra khi doc tep hoac goi API nap du lieu."""


class ThieuCotError(LoiDuAnError):
    """Ngoai le xay ra khi bang du lieu thieu cot bat buoc."""


class TrinhNapDuLieu(ABC):
    """Lop truu tuong dinh nghia khuon chung cho cac trinh nap du lieu."""

    def __init__(self, duong_dan: str | Path) -> None:
        self._duong_dan = Path(duong_dan)

    @property
    def duong_dan(self) -> Path:
        """Tra ve duong dan tep hoac thu muc du lieu."""
        return self._duong_dan

    @abstractmethod
    def nap(self) -> pd.DataFrame:
        """Doc du lieu va tra ve bang pandas DataFrame."""

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(duong_dan='{self._duong_dan}')"