from flask_sqlalchemy import SQLAlchemy
from flask import Flask
from datetime import datetime


#Flask uygulması
app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] =  "sqlite:///dental.db"
app.config["SQLALCEMY_TRACK_MODIFICATIONS"] = False

#Veritabanı nesnesi
db = SQLAlchemy(app)

#kullanıcı modeli
class User(db.Model):
    id = db.Column(db.Integar, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


    #  kullaıcının dişleri
    teeth = db.relationship('Tooth', backref='user', lazy=True)

    #kullanıcının geçmiş tedavileri
    treatment_history = db.relationship('TreatmentHistory', backref='user', lazy=True)
                        

    # Diş Modeli
    class Tooth(db.Model):
        id = db.Column(db.Integer, primary_key=True)
        tooth_number = db.Column(db.Integer, nullable=False)
        region = db.Column(db.String(50))
        treatment_type = db.Column(db.string(50))
        user_id = db.Column(db.Integer, db.foreignkey('user.id', nullable=False))
    

    # Tedavi Geçmişi modeli
    class TreatmentHistory(db.Model):
        id = db.Column(db.Integer, primary_key=True)
        tooth_number = db.Column(db.Integer, nullable=False)
        treatment_type = db.Column(db.String(50), nullable=False)
        date = db.Column(db.DateTime, default=datetime.utcnow)
        user_id = db.Column(db.Integer, db.ForeignKey('user_id'),  nullable=False)

        # Flask CLI komutu : Veritabanı  Başlat
        @app.cli.commad("init-db")
        def init_db():
            db.drop_all()
            db.create_all()
            print(" Veritabanı başarıla oluşturuldu.")

        # Bu dosya direk çalıştırılırsa 
        if__name__= "__main__"
        with app.app_context():
            db.create_all()
            print("veritababnı elle oluşturuldu.")
           