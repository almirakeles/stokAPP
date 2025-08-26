from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from config import SQLALCHEMY_DATABASE_URI, SQLALCHEMY_TRACK_MODIFICATIONS, SECRET_KEY
import os
# =========================
# 1. Flask ve DB Ayarları
# =========================
templates_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")
app = Flask(__name__, template_folder=templates_path)


# MySQL bağlantısı
app.config["SQLALCHEMY_DATABASE_URI"] = SQLALCHEMY_DATABASE_URI
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = SQLALCHEMY_TRACK_MODIFICATIONS
app.secret_key = SECRET_KEY
db = SQLAlchemy(app)

# =========================
# 2. Modeller
# =========================
class Ilac(db.Model):
    __tablename__ = "ilaclar"
    id = db.Column(db.Integer, primary_key=True)
    barkod = db.Column(db.String(50), unique=True, nullable=False)
    ad = db.Column(db.String(100), nullable=False)
    kategori = db.Column(db.String(50))
    birim = db.Column(db.String(20), default="adet")
    min_stok = db.Column(db.Integer, default=0)
    mevcut_stok = db.Column(db.Integer, default=0)
    alis_fiyati = db.Column(db.Float, default=0.0)
    satis_fiyati = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    def kritik_mi(self):
        return self.mevcut_stok <= self.min_stok

class Hareket(db.Model):
    __tablename__ = "hareketler"
    id = db.Column(db.Integer, primary_key=True)
    ilac_id = db.Column(db.Integer, db.ForeignKey("ilaclar.id"), nullable=False)
    tip = db.Column(db.Enum("giris", "cikis"), nullable=False)
    miktar = db.Column(db.Integer, nullable=False)
    hedef = db.Column(db.String(100))
    birim_fiyat = db.Column(db.Float)
    toplam_fiyat = db.Column(db.Float)
    aciklama = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.now)

# =========================
# 3. DB Oluştur
# =========================
with app.app_context():
    db.create_all()

# =========================
# 4. Ana Sayfa / Ürün Listesi
# =========================
@app.route("/")
def index():
    urunler = Ilac.query.all()
    return render_template("urunler.html", urunler=urunler)

# =========================
# 5. Ürün Ekleme (Manuel + Barkod)
# =========================
@app.route("/urun_ekle", methods=["GET", "POST"])
def urun_ekle():
    if request.method == "POST":
        barkod = request.form["barkod"].strip()
        ad = request.form["ad"].strip()
        kategori = request.form.get("kategori", "").strip()
        birim = request.form.get("birim", "adet").strip()
        min_stok = int(request.form.get("min_stok", 0))
        mevcut_stok = int(request.form.get("mevcut_stok", 0))
        alis_fiyati = float(request.form.get("alis_fiyati", 0))
        satis_fiyati = float(request.form.get("satis_fiyati", 0))

        if not barkod or not ad:
            flash("Barkod ve Ürün adı zorunludur!", "danger")
            return redirect(url_for("urun_ekle"))

        mevcut = Ilac.query.filter_by(barkod=barkod).first()
        if mevcut:
            flash("Bu barkod zaten kayıtlı!", "warning")
            return redirect(url_for("urun_ekle"))

        yeni = Ilac(
            barkod=barkod,
            ad=ad,
            kategori=kategori,
            birim=birim,
            min_stok=min_stok,
            mevcut_stok=mevcut_stok,
            alis_fiyati=alis_fiyati,
            satis_fiyati=satis_fiyati
        )
        db.session.add(yeni)
        db.session.commit()
        flash("Ürün başarıyla eklendi!", "success")
        return redirect(url_for("index"))

    return render_template("urun_ekle.html")

# =========================
# 6. Ürün Düzenleme
# =========================
@app.route("/urun_duzenle/<int:id>", methods=["GET", "POST"])
def urun_duzenle(id):
    urun = Ilac.query.get_or_404(id)
    if request.method == "POST":
        urun.ad = request.form["ad"].strip()
        urun.kategori = request.form.get("kategori", "").strip()
        urun.birim = request.form.get("birim", "adet").strip()
        urun.min_stok = int(request.form.get("min_stok", 0))
        urun.mevcut_stok = int(request.form.get("mevcut_stok", urun.mevcut_stok))
        urun.alis_fiyati = float(request.form.get("alis_fiyati", urun.alis_fiyati))
        urun.satis_fiyati = float(request.form.get("satis_fiyati", urun.satis_fiyati))
        db.session.commit()
        flash("Ürün başarıyla güncellendi!", "success")
        return redirect(url_for("index"))
    return render_template("urun_duzenle.html", urun=urun)

# =========================
# 7. Stok Çıkışı / Tedarik
# =========================
@app.route("/stok_cikis/<int:id>", methods=["GET", "POST"])
def stok_cikis(id):
    urun = Ilac.query.get_or_404(id)
    if request.method == "POST":
        miktar = int(request.form.get("miktar", 0))
        hedef = request.form.get("hedef", "")
        birim_fiyat = float(request.form.get("birim_fiyat", urun.satis_fiyati))
        toplam_fiyat = miktar * birim_fiyat

        if miktar > urun.mevcut_stok:
            flash("Mevcut stok miktarından fazla çıkış yapılamaz!", "danger")
            return redirect(url_for("stok_cikis", id=id))

        urun.mevcut_stok -= miktar
        hareket = Hareket(
            ilac_id=urun.id,
            tip="cikis",
            miktar=miktar,
            hedef=hedef,
            birim_fiyat=birim_fiyat,
            toplam_fiyat=toplam_fiyat
        )
        db.session.add(hareket)
        db.session.commit()
        flash("Stok çıkışı başarıyla kaydedildi!", "success")
        return redirect(url_for("index"))
    return render_template("stok_cikis.html", urun=urun)

# =========================
# 8. Uygulamayı Çalıştır
# =========================
if __name__ == "__main__":
    app.run(debug=True)



