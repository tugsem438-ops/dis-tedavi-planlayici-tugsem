from flask import Flask, render_template, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os

# Flask uygulamasını başlat
app = Flask(__name__)

# Proje klasör yolunu al
basedir = os.path.abspath(os.path.dirname(__file__))

# Veritabanı bağlantı ayarları (SQLite dosyası proje klasöründe)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'teethplanner.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# SQLAlchemy ile veritabanı başlatılıyor
db = SQLAlchemy(app)

# Kullanıcı Modeli
class User(db.Model):
    __tablename__ = 'users'  # Tablo ismi

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Kullanıcının dişleri 
    teeth = db.relationship('Tooth', backref='user', lazy=True)

    # Kullanıcının tedavi geçmişi 
    treatment_history = db.relationship('TreatmentHistory', backref='user', lazy=True)

    def __repr__(self):
        return f"<User {self.name}>"


# Diş Modeli
class Tooth(db.Model):
    __tablename__ = 'teeth'

    id = db.Column(db.Integer, primary_key=True)
    tooth_number = db.Column(db.Integer, nullable=False)
    region = db.Column(db.String(50), nullable=True)
    
    # Hangi kullanıcıya ait
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    # Bir dişin tedavi geçmişi
    treatments = db.relationship('TreatmentHistory', backref='tooth', lazy=True)

    def __repr__(self):
        return f"<Tooth {self.tooth_number} (User {self.user_id})>"


# Tedavi Türü Modeli
class TreatmentType(db.Model):
    __tablename__ = 'treatment_types'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(255), nullable=True)
    base_price = db.Column(db.Integer, nullable=False)

    # Bu tedavi türünün geçmiş kayıtları
    treatment_histories = db.relationship('TreatmentHistory', backref='treatment_type', lazy=True)

    def __repr__(self):
        return f"<TreatmentType {self.name}>"


# Tedavi Geçmişi Modeli
class TreatmentHistory(db.Model):
    __tablename__ = 'treatment_histories'

    id = db.Column(db.Integer, primary_key=True)

    # Hangi kullanıcıya ait
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Hangi dişe ait
    tooth_id = db.Column(db.Integer, db.ForeignKey('teeth.id'), nullable=False)
    
    # Hangi tedavi türü
    treatment_type_id = db.Column(db.Integer, db.ForeignKey('treatment_types.id'), nullable=False)

    treatment_date = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<TreatmentHistory User:{self.user_id} Tooth:{self.tooth_id} Treatment:{self.treatment_type_id}>"


# Ana sayfa: index.html render et
@app.route('/')
def index():
    return render_template('index.html')


# Tüm tedavi türlerini JSON olarak getir
@app.route('/api/treatments', methods=['GET'])
def get_treatment_types():
    treatments = TreatmentType.query.all()
    data = []
    for t in treatments:
        data.append({
            'id': t.id,
            'name': t.name,
            'description': t.description,
            'base_price': t.base_price
        })
    return jsonify(data)


# Yeni kullanıcı oluştur
@app.route('/api/users', methods=['POST'])
def create_user():
    data = request.json or {}
    name = data.get('name')
    email = data.get('email')

    if not name or not email:
        return jsonify({'error': 'Eksik bilgi gönderildi'}), 400

    # Email zaten kayıtlı mı kontrol et
    existing_user = User.query.filter_by(email=email).first()
    if existing_user:
        return jsonify({'error': 'Bu email zaten kayıtlı'}), 409

    user = User(name=name, email=email)
    db.session.add(user)
    db.session.commit()

    return jsonify({'message': 'Kullanıcı oluşturuldu', 'user_id': user.id}), 201


# Diş bilgisi ve tedavi seçimini kaydet
@app.route('/api/treatment', methods=['POST'])
def save_treatment():
    data = request.json or {}

    user_id = data.get('user_id')
    tooth_number = data.get('tooth_number')
    region = data.get('region')
    treatment_type_id = data.get('treatment_type_id')

    # Zorunlu alan kontrolü
    if not all([user_id, tooth_number, region, treatment_type_id]):
        return jsonify({'error': 'Eksik bilgi gönderildi'}), 400

    # Kullanıcı var mı kontrol et
    user = User.query.get(user_id)
    if not user:
        return jsonify({'error': 'Kullanıcı bulunamadı'}), 404

    # Varolan diş kaydını ara
    tooth = Tooth.query.filter_by(user_id=user_id, tooth_number=tooth_number, region=region).first()

    if not tooth:
        # Yoksa yeni diş kaydı oluştur
        tooth = Tooth(tooth_number=tooth_number, region=region, user_id=user_id)
        db.session.add(tooth)
        db.session.commit()

    # Tedavi kaydını oluştur
    treatment = TreatmentHistory(
        user_id=user_id,
        tooth_id=tooth.id,
        treatment_type_id=treatment_type_id,
        treatment_date=datetime.utcnow()
    )
    db.session.add(treatment)
    db.session.commit()

    return jsonify({'message': 'Tedavi kaydı oluşturuldu'}), 201


# Belirli bir kullanıcının tedavi geçmişini getir
@app.route('/api/user/<int:user_id>/history', methods=['GET'])
def get_user_history(user_id):
    history = TreatmentHistory.query.filter_by(user_id=user_id).all()

    data = []
    for h in history:
        data.append({
            'tooth_id': h.tooth_id,
            'treatment_type': h.treatment_type.name,
            'price': h.treatment_type.base_price,
            'treatment_date': h.treatment_date.strftime('%Y-%m-%d')
        })
    return jsonify(data)


# Flask CLI komutu: Veritabanını başlat 
@app.cli.command("init-db")
def init_db():
    db.drop_all()
    db.create_all()

    # Örnek tedavi türleri ekle
    implant = TreatmentType(name="İmplant", description="Titanyum vida ve porselen üst yapı", base_price=5500)
    zirkonyum = TreatmentType(name="Zirkonyum Kaplama", description="Estetik kaplama", base_price=2500)
    kombo = TreatmentType(name="Zirkonyum + İmplant", description="Her ikisi bir arada", base_price=7500)

    db.session.add_all([implant, zirkonyum, kombo])
    db.session.commit()

    print("Veritabanı ve örnek veriler başarıyla oluşturuldu.")


# Uygulamayı başlat
if __name__ == '__main__':
    app.run(debug=True)
