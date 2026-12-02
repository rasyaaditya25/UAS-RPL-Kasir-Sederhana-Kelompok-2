import pytest

from Config.Database import Database
from Controllers.KasirController import KasirController
from Controllers.LaporanController import LaporanController
from Controllers.ProdukController import ProdukController


@pytest.fixture
def db():
    d = Database(":memory:")
    yield d
    d.close()


@pytest.fixture
def produk_ctl(db):
    return ProdukController(db)


@pytest.fixture
def kasir_ctl(db):
    return KasirController(db)


@pytest.fixture
def laporan_ctl(db):
    return LaporanController(db)


@pytest.fixture
def contoh(produk_ctl):
    """Tiga produk siap pakai; kembalikan id-nya."""
    a = produk_ctl.simpan("A-1", "Teh Botol", "Minuman", "5000", "10")
    b = produk_ctl.simpan("B-1", "Roti Coklat", "Makanan", "12.500", "3")
    c = produk_ctl.simpan("C-1", "Permen", "Snack", "1000", "0")
    return {"teh": a, "roti": b, "permen": c}
