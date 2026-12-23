"""Tek saat kaynağı. Testlerde bu fonksiyonlar değiştirilerek zamanda yolculuk yapılır."""
from datetime import date, datetime


def simdi() -> datetime:
    return datetime.now()


def bugun() -> date:
    return simdi().date()
