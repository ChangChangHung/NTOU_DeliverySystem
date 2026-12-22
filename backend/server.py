import os

from dotenv import load_dotenv
from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import URL, select
from sqlalchemy.exc import IntegrityError
#from sqlalchemy import text
from sqlalchemy import and_, or_
from sqlalchemy import select
#from sqlalchemy import func
from enum import Enum
from datetime import datetime, timedelta
import traceback
import utils
from functools import wraps
from decimal import Decimal, InvalidOperation
from sqlalchemy import update
import secrets
from decimal import Decimal
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)
from flask_jwt_extended import (
    JWTManager,
    create_access_token,
    create_refresh_token,
    get_jwt,
    jwt_required,
    get_jwt_identity
)

load_dotenv()

app = Flask(__name__)


# JWT 設定
app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY")
# Access Token 有效期限：1 小時
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=1)
# Refresh Token 有效期限：30 天
app.config["JWT_REFRESH_TOKEN_EXPIRES"] = timedelta(days=30)
# JWT 從 HTTP Header 接收
app.config["JWT_TOKEN_LOCATION"] = ["headers"]


if not app.config["JWT_SECRET_KEY"]:
    raise RuntimeError("未設定 JWT_SECRET_KEY")

# 初始化 JWT
jwt = JWTManager(app)

# MySQL 連線設定
app.config["SQLALCHEMY_DATABASE_URI"] = URL.create(
    drivername="mysql+pymysql",
    username=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    host=os.getenv("DB_HOST", "127.0.0.1"),
    port=int(os.getenv("DB_PORT", "3306")),
    database=os.environ["DB_NAME"],
    query={"charset": "utf8mb4"},
)

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# 餐廳
class Restaurants(db.Model):

    __tablename__ = "restaurants"
    restaurant_id = db.Column(db.Integer, primary_key=True)
    restaurant_name = db.Column(db.String(40), unique=True, nullable=False)
    restaurant_address = db.Column(db.String(80), nullable=False)

    def to_dict(self):
        return {
            "restaurant_id": self.restaurant_id,
            "restaurant_name": self.restaurant_name,
            "restaurant_address": self.restaurant_address,
        }

# 餐點
class Meals(db.Model):

    __tablename__ = "meals"
    meal_id = db.Column(db.Integer, primary_key=True)
    meal_name = db.Column(db.String(40), unique=False, nullable=False)

    # 外鍵：對應 restaurants 資料表的 id
    restaurant_id = db.Column(
        db.Integer,
        db.ForeignKey("restaurants.restaurant_id"),
        nullable=False
    )

    price = db.Column(db.Integer, nullable=False)

    def to_dict(self):
        return {
            "meal_id": self.meal_id,
            "meal_name": self.meal_name,
            "restaurant_id": self.restaurant_id,
            "price": self.price,
        }

#使用者狀態
class UserStatus(Enum):
    NORMAL = "normal"
    DELIVERER = "deliverer"

#使用者
class Users(db.Model):
    __tablename__ = "users"

    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_name = db.Column(db.String(20),unique=True,nullable=False)
    password = db.Column(db.String(255),nullable=False)
    user_state = db.Column(db.Enum(UserStatus),nullable=False,default=UserStatus.NORMAL)

    # 設定密碼
    def set_password(self, password):
        self.password = generate_password_hash(
            password,
            method="scrypt"
        )


    # 驗證密碼
    def check_password(self, password):

        return check_password_hash(
            self.password,
            password
        )

    # 切換為一般狀態
    def switch_to_normal(self):
        self.user_status = UserStatus.NORMAL

    # 切換為外送狀態
    def switch_to_deliverer(self):
        self.user_status = UserStatus.DELIVERER

#訂單狀態
class OrderState(Enum):
    IN_CART = "in_cart"       # 未下單
    PENDING = "pending"       # 等待處理
    PROCESSING = "processing" # 處理中
    COMPLETED = "completed"   # 已完成
    CANCELLED = "cancelled"   # 已取消

#訂單
class Orders(db.Model):
    __tablename__ = "orders"

    order_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    buyer_id = db.Column(db.Integer,db.ForeignKey("users.user_id"),nullable=False)
    meal_id = db.Column(db.Integer,db.ForeignKey("meals.meal_id"),nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    timestamp = db.Column(db.DateTime, nullable=False)
    note = db.Column(db.String(100), nullable=True)

    order_state = db.Column(
        db.Enum(OrderState),
        nullable=False,
        default=OrderState.PENDING
    )

    buyer = db.relationship("Users", backref="orders")
    meal = db.relationship("Meals", backref="orders")

#承接訂單
class Delivery(db.Model):
    __tablename__ = "delivery"

    buyer_id = db.Column(db.Integer,db.ForeignKey("users.user_id"),primary_key=True,nullable=False)
    timestamp = db.Column(db.DateTime,primary_key=True,nullable=False)
    deliverer_id = db.Column(db.Integer,db.ForeignKey("users.user_id"),nullable=True)
    pickup_address = db.Column(db.String(120),nullable=False)

    buyer = db.relationship(
        "Users",
        foreign_keys=[buyer_id],
        backref="delivery_requests"
    )

    deliverer = db.relationship(
        "Users",
        foreign_keys=[deliverer_id],
        backref="accepted_deliveries"
    )

#餐廳評論
class RestaurantReviews(db.Model):
    __tablename__ = "restaurant_reviews"

    restaurant_id = db.Column(db.Integer,db.ForeignKey("restaurants.restaurant_id"),primary_key=True,nullable=False)
    user_id = db.Column(db.Integer,db.ForeignKey("users.user_id"),primary_key=True,nullable=False)
    timestamp = db.Column(db.DateTime,primary_key=True,nullable=False)
    stars = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text, nullable=True)

    # 關聯至 Restaurants
    restaurant = db.relationship(
        "Restaurants",
        backref="reviews"
    )

    # 關聯至 Users
    user = db.relationship(
        "Users",
        backref="restaurant_reviews"
    )

#JWT token 黑名單
class JWTBlocklist(db.Model):
    __tablename__ = "jwt_blocklist"

    jti = db.Column(db.String(36),primary_key=True,nullable=False)
    user_id = db.Column(db.Integer,db.ForeignKey("users.user_id"),nullable=False)
    token_type = db.Column(db.String(10),nullable=False)

    # Token 的過期時間（Unix timestamp）
    expires_at = db.Column(db.BigInteger,nullable=False)
    revoked_at = db.Column(db.DateTime,nullable=False,default=datetime.now)

#管理員帳號
class Admins(db.Model):
    __tablename__ = "admins"

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        primary_key=True,
        nullable=False
    )

    user = db.relationship(
        "Users",
        backref="admin"
    )

#聊天訊息
class Messages(db.Model):
    __tablename__ = "messages"

    sender_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False
    )

    receiver_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False
    )

    time_stamp = db.Column(
        db.DateTime,
        primary_key=True,
        nullable=False
    )

    msg = db.Column(
        db.Text,
        nullable=False
    )

    # 傳送者
    sender = db.relationship(
        "Users",
        foreign_keys=[sender_id],
        backref="sent_messages"
    )

    # 接收者
    receiver = db.relationship(
        "Users",
        foreign_keys=[receiver_id],
        backref="received_messages"
    )

    def to_dict(self):
        return {
            "sender_id": self.sender_id,
            "receiver_id": self.receiver_id,
            "time_stamp": self.time_stamp.strftime(
                "%Y-%m-%d %H:%M:%S.%f"
            ),
            "msg": self.msg
        }

#錢包
class Wallet(db.Model):
    __tablename__ = "wallet"

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False
    )

    balance = db.Column(
        db.Numeric(12, 2),
        nullable=False,
        default=0.00
    )

    user = db.relationship(
        "Users",
        backref=db.backref("wallet", uselist=False)
    )

#訂單QR code
class OrderQRCode(db.Model):
    __tablename__ = "order_qrcode"

    buyer_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False
    )

    timestamp = db.Column(
        db.DateTime,
        primary_key=True,
        nullable=False
    )

    qr_token = db.Column(
        db.String(255),
        unique=True,
        nullable=False
    )

    buyer = db.relationship(
        "Users",
        backref="order_qrcodes"
    )

#訂單deadline
class OrderDeadline(db.Model):
    __tablename__ = "order_deadline"

    buyer_id = db.Column(
        db.Integer,
        primary_key=True,
        nullable=False
    )

    timestamp = db.Column(
        db.DateTime,
        primary_key=True,
        nullable=False
    )

    deadline = db.Column(
        db.DateTime,
        nullable=False
    )

    delivery = db.relationship(
        "Delivery",
        backref=db.backref("order_deadline", uselist=False)
    )

    __table_args__ = (
        db.ForeignKeyConstraint(
            ["buyer_id", "timestamp"],
            ["delivery.buyer_id", "delivery.timestamp"],
            ondelete="CASCADE"
        ),
    )

def admin_required():

    def decorator(func):

        @wraps(func)
        @jwt_required()
        def wrapper(*args, **kwargs):

            try:
                # 從 JWT 取得 user_id
                user_id = int(get_jwt_identity())

                # 確認是否為管理者
                admin = db.session.get(Admins, user_id)

                if admin is None:
                    return jsonify({
                        "success": False,
                        "message": "沒有管理者權限"
                    }), 403

                return func(*args, **kwargs)

            except Exception as e:
                db.session.rollback()
                return utils.general_exception_log(
                    e,
                    "管理者權限驗證失敗"
                )

        return wrapper

    return decorator

# 測試後端是否正常運作
@app.get("/")
def index():
    return jsonify({"message": "Flask API is running"})


# 查詢所有餐廳
@app.get("/api/view_all_restaurants")
def get_restaurants():
    restaurants = db.session.execute(
        select(Restaurants).order_by(Restaurants.restaurant_id)
    ).scalars().all()

    return jsonify([
        restaurant.to_dict()
        for restaurant in restaurants
    ])


# 查詢所有餐點
@app.get("/api/view_all_meals")
def get_meals():
    meals = db.session.execute(
        select(Meals).order_by(Meals.meal_id)
    ).scalars().all()

    return jsonify([
        meal.to_dict()
        for meal in meals
    ])


# 新增餐廳 (管理者身分驗證)
@app.post("/api/add_new_restaurant")
@admin_required()
def create_restaurant():
    data, notJsonError = utils.get_json_object()
    if notJsonError:
        return notJsonError

    restaurant_name = data.get("restaurant_name")
    restaurant_address = data.get("restaurant_address")

    if not isinstance(restaurant_name, str) or not restaurant_name.strip():
        return jsonify({"error": "restaurant_name 不可為空"}), 400

    if not isinstance(restaurant_address, str) or not restaurant_address.strip():
        return jsonify({"error": "restaurant_address 不可為空"}), 400

    restaurant_name = restaurant_name.strip()
    restaurant_address = restaurant_address.strip()

    if len(restaurant_name) > 40:
        return jsonify({"error": "餐廳名稱最多 40 個字"}), 400

    if len(restaurant_address) > 80:
        return jsonify({"error": "餐廳地址最多 80 個字"}), 400

    restaurant = Restaurants(
        restaurant_name=restaurant_name,
        restaurant_address=restaurant_address
    )

    try:
        db.session.add(restaurant)
        db.session.flush()

        response_payload = restaurant.to_dict()

        db.session.commit()

        return jsonify(response_payload), 201

    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "餐廳已存在"}), 409

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(e, "新增餐廳失敗")


# 新增餐點 (管理者身分驗證)
@app.post("/api/add_new_meal")
@admin_required()
def create_meal():
    data, notJsonError = utils.get_json_object()
    if notJsonError:
        return notJsonError

    meal_name = data.get("meal_name")
    restaurant_id = data.get("restaurant_id")
    price = data.get("price")

    if not isinstance(meal_name, str) or not meal_name.strip():
        return jsonify({"error": "meal_name 不可為空"}), 400

    meal_name = meal_name.strip()

    if len(meal_name) > 40:
        return jsonify({"error": "餐點名稱最多 40 個字"}), 400

    restaurant_id, err = utils.validate_positive_int(
        restaurant_id, "restaurant_id"
    )
    if err:
        return err

    price, err = utils.validate_positive_int(price, "price")
    if err:
        return err

    if price > 2_147_483_647:
        return jsonify({
            "error": "價格超過資料庫可儲存的整數範圍"
        }), 400

    meal = Meals(
        meal_name=meal_name,
        restaurant_id=restaurant_id,
        price=price
    )

    try:
        db.session.add(meal)
        db.session.flush()

        response_payload = meal.to_dict()

        db.session.commit()

        return jsonify(response_payload), 201

    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "error": "新增餐點失敗，請確認 restaurant_id 是否存在"
        }), 409

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(e, "新增餐點失敗")

# 刪除餐廳 (管理者身分驗證)
@app.delete("/api/delete_restaurant")
@admin_required()
def delete_restaurant():
    data, notJsonError = utils.get_json_object()

    if notJsonError:
        return notJsonError

    restaurant_id = data.get("restaurant_id")

    # 驗證restaurant_id
    restaurant_id, notPositiveNumErr = utils.validate_positive_int(restaurant_id,"restaurant_id")
    if notPositiveNumErr:
        return notPositiveNumErr

    restaurant = db.session.get(Restaurants, restaurant_id)

    if restaurant is None:
        return jsonify({"error": "無此餐廳id"}), 404

    try:
        db.session.delete(restaurant)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "餐廳仍有餐點，無法刪除"}), 409

    return jsonify({"message": "刪除成功"}), 200

# 刪除餐點 (管理者身分驗證)
@app.delete("/api/delete_meal")
@admin_required()
def delete_meal():
    data, notJsonError = utils.get_json_object()

    if notJsonError:
        return notJsonError

    meal_id = data.get("meal_id")

    # 驗證meal_id
    meal_id, notPositiveNumErr = utils.validate_positive_int(meal_id,"meal_id")
    if notPositiveNumErr:
        return notPositiveNumErr

    meal = db.session.get(Meals, meal_id)

    if meal is None:
        return jsonify({"error": "無此餐點id"}), 404

    try:
        db.session.delete(meal)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "此餐點已有訂單紀錄，無法刪除"}), 409

    return jsonify({"message": "刪除成功"}), 200

# 查詢餐廳所有餐點
@app.post("/api/view_meals_of_restaurant")
def get_restaurant_meals():
    data, notJsonError = utils.get_json_object()
    if notJsonError:
        return notJsonError

    restaurant_name = data.get("restaurant_name")

    if not isinstance(restaurant_name, str) or not restaurant_name.strip():
        return jsonify({"error": "restaurant_name 不可為空"}), 400

    restaurant = db.session.execute(
        select(Restaurants).where(
            Restaurants.restaurant_name == restaurant_name.strip()
        )
    ).scalar_one_or_none()

    if restaurant is None:
        return jsonify({"error": "無此餐廳"}), 404

    meals = db.session.execute(
        select(Meals)
        .where(Meals.restaurant_id == restaurant.restaurant_id)
        .order_by(Meals.meal_id)
    ).scalars().all()

    return jsonify([
        meal.to_dict()
        for meal in meals
    ]), 200

# 新增使用者
@app.post("/api/add_new_user")
def create_user():

    data, notJsonError = utils.get_json_object()

    if notJsonError:
        return notJsonError

    # 檢查必要欄位
    user_name = data.get("user_name")
    password = data.get("password")

    if not isinstance(user_name, str) or not user_name.strip():
        return jsonify({
            "success": False,
            "message": "user_name 不可為空"
        }), 400

    if not isinstance(password, str) or not password:
        return jsonify({
            "success": False,
            "message": "password 不可為空"
        }), 400

    user_name = user_name.strip()

    # 檢查使用者名稱是否已存在
    existing_user = Users.query.filter_by(
        user_name=user_name
    ).first()

    if existing_user:
        return jsonify({
            "success": False,
            "message": "使用者名稱已存在"
        }), 409

    # 建立使用者
    new_user = Users(
        user_name=user_name,
        user_state=UserStatus.NORMAL
    )

    # 設定密碼
    new_user.set_password(password)

    try:
        db.session.add(new_user)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "使用者建立成功",
            "user_id": new_user.user_id
        }), 201

    except IntegrityError:
        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "使用者名稱已存在"
        }), 409

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(e, "建立使用者失敗")

# 刪除使用者 (管理者身分驗證)
@app.delete("/api/delete_user")
@admin_required()
def delete_user():

    data, notJsonError = utils.get_json_object()
    if notJsonError:
        return notJsonError

    user_id = data.get("user_id")

    # 驗證user_id
    user_id, notPositiveNumErr = utils.validate_positive_int(user_id,"user_id")
    if notPositiveNumErr:
        return notPositiveNumErr

    user = db.session.get(Users, user_id)

    if user is None:
        return jsonify({"error": "無此使用者id"}), 404

    try:
        db.session.delete(user)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "此使用者有下單或接單紀錄未完成，無法刪除"}), 409

    return jsonify({"message": "刪除成功"}), 200

# 查看所有使用者 (管理者身分驗證)
@app.get("/api/view_all_users")
@admin_required()
def view_all_users():

    try:
        users = db.session.execute(
            select(Users).order_by(Users.user_id)
        ).scalars().all()

        return jsonify([
            {
                "user_id": user.user_id,
                "user_name": user.user_name,
                "user_state": user.user_state.value
            }
            for user in users
        ]), 200

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(
            e,
            "查詢使用者失敗"
        )

# 登入
@app.post("/api/verify_user")
def verify_user():

    data, notJsonError = utils.get_json_object()

    if notJsonError:
        return notJsonError

    user_name = data.get("user_name")
    password = data.get("password")

    # 檢查必要欄位
    if not isinstance(user_name, str) or not user_name.strip():
        return jsonify({
            "success": False,
            "message": "user_name 不可為空"
        }), 400

    if not isinstance(password, str) or not password:
        return jsonify({
            "success": False,
            "message": "password 不可為空"
        }), 400

    user_name = user_name.strip()

    # 查詢使用者
    user = Users.query.filter_by(
        user_name=user_name
    ).first()

    # 使用者不存在
    if user is None:
        return jsonify({
            "success": False,
            "message": "使用者名稱或密碼錯誤"
        }), 401

    # 驗證密碼
    if not user.check_password(password):
        return jsonify({
            "success": False,
            "message": "使用者名稱或密碼錯誤"
        }), 401

    # 檢查使用者狀態
    if user.user_state not in (
        UserStatus.NORMAL,
        UserStatus.DELIVERER
    ):
        return jsonify({
            "success": False,
            "message": "帳號狀態異常"
        }), 403

    # 產生 Access Token
    access_token = create_access_token(
        identity=str(user.user_id)
    )

    # 產生 Refresh Token
    refresh_token = create_refresh_token(
        identity=str(user.user_id)
    )

    # 登入成功
    return jsonify({
        "success": True,
        "message": "登入成功",
        "user": {
            "user_id": user.user_id,
            "user_name": user.user_name,
            "user_state": user.user_state.value
        },
        "tokens": {
            "access_token": access_token,
            "refresh_token": refresh_token
        }
    }), 200

# 更新 Access Token
@app.post("/api/refresh_token")
@jwt_required(refresh=True)
def refresh_token():

    try:
        # 從 Refresh Token 取得使用者 ID
        user_id = get_jwt_identity()

        # 確認使用者是否仍然存在
        user = db.session.get(Users, int(user_id))

        if user is None:
            return jsonify({
                "success": False,
                "message": "使用者不存在"
            }), 404

        # 檢查使用者狀態
        if user.user_state not in (
            UserStatus.NORMAL,
            UserStatus.DELIVERER
        ):
            return jsonify({
                "success": False,
                "message": "帳號狀態異常"
            }), 403

        # 產生新的 Access Token
        new_access_token = create_access_token(
            identity=str(user.user_id)
        )

        return jsonify({
            "success": True,
            "message": "Access Token 更新成功",
            "access_token": new_access_token
        }), 200

    except Exception as e:
        db.session.rollback()

        print(f"錯誤類型：{type(e).__name__}")
        print(f"錯誤訊息：{str(e)}")
        traceback.print_exc()

        return jsonify({
            "success": False,
            "message": "更新 Access Token 失敗",
            "error_type": type(e).__name__,
            "error_message": str(e)
        }), 500

# 登出（撤銷 Access Token）
@app.post("/api/logout")
@jwt_required()
def logout():

    try:
        # 取得目前 JWT 的資料
        jwt_data = get_jwt()

        # 取得 JWT ID
        jti = jwt_data["jti"]

        # 取得使用者 ID
        user_id = int(get_jwt_identity())

        # 建立黑名單紀錄
        revoked_token = JWTBlocklist(
            jti=jti,
            user_id=user_id,
            token_type=jwt_data["type"],
            expires_at=jwt_data["exp"],
            revoked_at=datetime.now()
        )

        db.session.add(revoked_token)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Access Token 登出成功"
        }), 200

    except Exception as e:
        db.session.rollback()

        print(f"錯誤類型：{type(e).__name__}")
        print(f"錯誤訊息：{str(e)}")
        traceback.print_exc()

        return jsonify({
            "success": False,
            "message": "Access Token 登出失敗",
            "error_type": type(e).__name__,
            "error_message": str(e)
        }), 500

# 登出（撤銷 Refresh Token）
@app.post("/api/logout_refresh")
@jwt_required(refresh=True)
def logout_refresh():

    try:
        # 取得目前 JWT 的資料
        jwt_data = get_jwt()

        # 取得 JWT ID
        jti = jwt_data["jti"]

        # 取得使用者 ID
        user_id = int(get_jwt_identity())

        # 建立黑名單紀錄
        revoked_token = JWTBlocklist(
            jti=jti,
            user_id=user_id,
            token_type=jwt_data["type"],
            expires_at=jwt_data["exp"],
            revoked_at=datetime.now()
        )

        db.session.add(revoked_token)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "Refresh Token 登出成功"
        }), 200

    except Exception as e:
        db.session.rollback()

        print(f"錯誤類型：{type(e).__name__}")
        print(f"錯誤訊息：{str(e)}")
        traceback.print_exc()

        return jsonify({
            "success": False,
            "message": "Refresh Token 登出失敗",
            "error_type": type(e).__name__,
            "error_message": str(e)
        }), 500

# 新增訂單(pending) (使用者登入功能)
@app.post("/api/add_new_order")
@jwt_required()
def add_new_order():

    # 從 JWT 取得 buyer_id
    try:
        buyer_id = int(get_jwt_identity())
    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "JWT 使用者 ID 格式錯誤"
        }), 401

    buyer_id, err = utils.validate_positive_int(buyer_id, "buyer_id")
    if err:
        return err

    data, notJsonError = utils.get_json_object()
    if notJsonError:
        return notJsonError

    meals = data.get("meals")

    if not isinstance(meals, list) or len(meals) == 0:
        return jsonify({
            "success": False,
            "message": "meals 必須是非空陣列"
        }), 400

    # 確認買家是否存在
    buyer = db.session.get(Users, buyer_id)

    if buyer is None:
        return jsonify({
            "success": False,
            "message": "使用者不存在"
        }), 404

    new_orders = []

    # 逐一驗證餐點
    for meal_data in meals:

        if not isinstance(meal_data, dict):
            return jsonify({
                "success": False,
                "message": "meals 中的資料格式錯誤"
            }), 400

        meal_id = meal_data.get("meal_id")
        quantity = meal_data.get("quantity")
        note = meal_data.get("note")

        meal_id, err = utils.validate_positive_int(
            meal_id, "meal_id"
        )
        if err:
            return err

        quantity, err = utils.validate_positive_int(
            quantity, "quantity"
        )
        if err:
            return err

        if quantity > 2_147_483_647:
            return jsonify({
                "success": False,
                "message": "quantity 超過資料庫可儲存的整數範圍"
            }), 400

        if note is not None and (
            not isinstance(note, str) or len(note) > 100
        ):
            return jsonify({
                "success": False,
                "message": "note 格式錯誤或超過 100 個字元"
            }), 400

        # 確認餐點是否存在
        meal = db.session.get(Meals, meal_id)

        if meal is None:
            return jsonify({
                "success": False,
                "message": f"meal_id {meal_id} 不存在"
            }), 404

        new_orders.append(
            Orders(
                buyer_id=buyer_id,
                meal_id=meal_id,
                quantity=quantity,
                note=note,
                order_state=OrderState.PENDING
            )
        )

    try:
        # 鎖定使用者資料列，避免同秒併發下單
        locked_buyer = db.session.execute(
            select(Users.user_id)
            .where(Users.user_id == buyer_id)
            .with_for_update()
        ).scalar_one_or_none()

        if locked_buyer is None:
            return jsonify({
                "success": False,
                "message": "使用者不存在"
            }), 404

        # timestamp 精確至秒
        timestamp = datetime.now().replace(microsecond=0)

        # 檢查同一秒是否已有訂單
        existing_order = db.session.execute(
            select(Orders.order_id)
            .where(
                Orders.buyer_id == buyer_id,
                Orders.timestamp == timestamp
            )
            .limit(1)
            .with_for_update()
        ).first()

        existing_delivery = db.session.execute(
            select(Delivery.buyer_id)
            .where(
                Delivery.buyer_id == buyer_id,
                Delivery.timestamp == timestamp
            )
            .with_for_update()
        ).first()

        if existing_order is not None or existing_delivery is not None:
            return jsonify({
                "success": False,
                "message": "這一秒已有同一買家的訂單，請稍後再下單"
            }), 409

        # 設定共用 timestamp
        for order in new_orders:
            order.timestamp = timestamp

        db.session.add_all(new_orders)
        db.session.flush()

        # commit 前建立 response，避免 ORM 物件過期
        response_payload = {
            "success": True,
            "message": "訂單建立成功",
            "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "orders": [
                {
                    "order_id": order.order_id,
                    "buyer_id": order.buyer_id,
                    "meal_id": order.meal_id,
                    "quantity": order.quantity,
                    "timestamp": order.timestamp.strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
                    "note": order.note,
                    "order_state": order.order_state.value
                }
                for order in new_orders
            ]
        }

        db.session.commit()

        return jsonify(response_payload), 201

    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "success": False,
            "message": "資料庫資料寫入失敗"
        }), 400

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(e, "建立訂單失敗")

# 查看訂單(使用者id+時間)
@app.get("/api/view_order_by_stamp")
def view_order_by_stamp():

    try:
        order_stamps = db.session.execute(
            select(
                Orders.buyer_id,
                Orders.timestamp
            ).distinct().order_by(
                Orders.timestamp.desc(),
                Orders.buyer_id
            )
        ).all()

        return jsonify([
            {
                "buyer_id": str(buyer_id),
                "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S")
            }
            for buyer_id, timestamp in order_stamps
        ]), 200

    except Exception:
        return jsonify({
            "success": False,
            "message": "查詢訂單紀錄失敗"
        }), 500

# 查看訂單(同一單所有餐點)
@app.post("/api/view_meals_of_order")
def view_meals_of_order():

    data, notJsonError = utils.get_json_object()
    if notJsonError:
        return notJsonError

    buyer_id = data.get("buyer_id")
    timestamp = data.get("timestamp")

    # 驗證buyer_id
    buyer_id, notPositiveNumErr = utils.validate_positive_int(buyer_id,"buyer_id")
    if notPositiveNumErr:
        return notPositiveNumErr

    # 驗證timestamp
    timestamp, timestampTypeErr = utils.validate_timestamp(timestamp)
    if timestampTypeErr:
        return timestampTypeErr

    try:
        # 查詢符合 buyer_id 和 timestamp 的所有訂單
        orders = db.session.execute(
            select(Orders)
            .where(
                Orders.buyer_id == buyer_id,
                Orders.timestamp == timestamp
            )
            .order_by(Orders.order_id)
        ).scalars().all()

        if not orders:
            return jsonify({
                "success": False,
                "message": "找不到符合條件的訂單"
            }), 404

        return jsonify([
            {
                "order_id": order.order_id,
                "buyer_id": order.buyer_id,
                "meal_id": order.meal_id,
                "quantity": order.quantity,
                "timestamp": order.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                "note": order.note,
                "order_state": order.order_state.value
            }
            for order in orders
        ]), 200

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(e,"查詢訂單失敗")

# 計算訂單總價（含外送費 10 元）
@app.post("/api/get_orders_cost")
@jwt_required()
def get_orders_cost():

    data, notJsonError = utils.get_json_object()

    if notJsonError:
        return notJsonError

    # 從 JWT 取得 buyer_id
    try:
        buyer_id = int(get_jwt_identity())
    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "JWT 使用者 ID 格式錯誤"
        }), 401

    # 驗證 timestamp
    timestamp = data.get("timestamp")

    if not isinstance(timestamp, str):
        return jsonify({
            "success": False,
            "message": "timestamp 格式錯誤"
        }), 400

    try:
        timestamp = datetime.strptime(
            timestamp,
            "%Y-%m-%d %H:%M:%S"
        )
    except ValueError:
        return jsonify({
            "success": False,
            "message": "timestamp 格式錯誤，請使用 YYYY-MM-DD HH:MM:SS"
        }), 400

    try:
        # 確認使用者是否存在
        user = db.session.get(Users, buyer_id)

        if user is None:
            return jsonify({
                "success": False,
                "message": "使用者不存在"
            }), 404

        # 查詢該筆訂單的所有餐點
        orders = db.session.execute(
            select(Orders).where(
                Orders.buyer_id == buyer_id,
                Orders.timestamp == timestamp
            )
        ).scalars().all()

        if not orders:
            return jsonify({
                "success": False,
                "message": "找不到對應的訂單"
            }), 404

        # 計算餐點總價
        meals_cost = sum(
            order.meal.price * order.quantity
            for order in orders
        )

        # 外送費
        delivery_fee = 10

        # 計算訂單總價
        total_cost = meals_cost + delivery_fee

        return jsonify({
            "success": True,
            "message": "訂單總價計算成功",
            "order": {
                "buyer_id": buyer_id,
                "timestamp": timestamp.strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "meals_cost": meals_cost,
                "delivery_fee": delivery_fee,
                "total_cost": total_cost
            }
        }), 200

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(e, "計算訂單總價失敗")


# 新增Delivery資料 (使用者登入功能)
@app.post("/api/add_new_delivery")
@jwt_required()
def add_new_delivery():

    # 從 JWT 取得 buyer_id
    try:
        buyer_id = int(get_jwt_identity())
    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "JWT 使用者 ID 格式錯誤"
        }), 401

    data, notJsonError = utils.get_json_object()
    if notJsonError:
        return notJsonError

    pickup_address = data.get("pickup_address")
    timestamp = data.get("timestamp")

    if (
        not isinstance(pickup_address, str)
        or not pickup_address.strip()
        or len(pickup_address.strip()) > 120
    ):
        return jsonify({
            "success": False,
            "message": "pickup_address 格式錯誤或超過 120 個字元"
        }), 400

    pickup_address = pickup_address.strip()

    buyer_id, err = utils.validate_positive_int(
        buyer_id, "buyer_id"
    )
    if err:
        return err

    timestamp, err = utils.validate_timestamp(timestamp)
    if err:
        return err

    try:
        # 確認買家是否存在
        buyer = db.session.get(Users, buyer_id)

        if buyer is None:
            return jsonify({
                "success": False,
                "message": "buyer_id 不存在"
            }), 404

        # 鎖定對應訂單，並依 order_id 排序
        orders = db.session.execute(
            select(Orders)
            .where(
                Orders.buyer_id == buyer_id,
                Orders.timestamp == timestamp
            )
            .order_by(Orders.order_id)
            .with_for_update()
        ).scalars().all()

        if not orders:
            return jsonify({
                "success": False,
                "message": "找不到對應的訂單"
            }), 404

        # 建立 Delivery
        new_delivery = Delivery(
            buyer_id=buyer_id,
            timestamp=timestamp,
            deliverer_id=None,
            pickup_address=pickup_address
        )

        db.session.add(new_delivery)

        response = {
            "success": True,
            "message": "外送需求建立成功",
            "delivery": {
                "buyer_id": new_delivery.buyer_id,
                "timestamp": new_delivery.timestamp.strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "deliverer_id": new_delivery.deliverer_id,
                "pickup_address": new_delivery.pickup_address
            }
        }

        db.session.commit()

        return jsonify(response), 201

    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "success": False,
            "message": "資料庫資料寫入失敗，可能已有對應的 Delivery"
        }), 409

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(e, "建立外送需求失敗")

# 查看對應訂單Delivery資料
@app.post("/api/view_delivery")
def view_delivery():
    data, notJsonError = utils.get_json_object()
    if notJsonError:
        return notJsonError

    buyer_id = data.get("buyer_id")
    timestamp = data.get("timestamp")

    # 驗證buyer_id
    buyer_id, notPositiveNumErr = utils.validate_positive_int(buyer_id,"buyer_id")
    if notPositiveNumErr:
        return notPositiveNumErr

    # 驗證timestamp
    timestamp, timestampTypeErr = utils.validate_timestamp(timestamp)
    if timestampTypeErr:
        return timestampTypeErr

    try:
        # 查詢符合 buyer_id 和 timestamp 的所有訂單
        deliverys = db.session.execute(
            select(Delivery)
            .where(
                Delivery.buyer_id == buyer_id,
                Delivery.timestamp == timestamp
            )
            .order_by(Delivery.buyer_id)
        ).scalars().all()

        if not deliverys:
            return jsonify({
                "success": False,
                "message": "找不到符合條件的外送資訊"
            }), 404

        return jsonify([
            {
                "buyer_id": delivery.buyer_id,
                "deliverer_id": delivery.deliverer_id,
                "pickup_address": delivery.pickup_address,
                "timestamp": delivery.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            }
            for delivery in deliverys
        ]), 200

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(e,"查詢外送資訊失敗")

# 取得特定使用者最近一次 orders
@app.get("/api/get_last_orders")
@jwt_required()
def get_last_orders():

    try:
        # 從 JWT 取得使用者 ID
        try:
            buyer_id = int(get_jwt_identity())
        except (ValueError, TypeError):
            return jsonify({
                "success": False,
                "message": "JWT 使用者 ID 格式錯誤"
            }), 401

        # 確認使用者是否存在
        buyer = db.session.get(Users, buyer_id)

        if buyer is None:
            return jsonify({
                "success": False,
                "message": "使用者不存在"
            }), 404

        # 查詢該使用者最近一次訂單的 timestamp
        last_timestamp = db.session.execute(
            select(Orders.timestamp)
            .where(Orders.buyer_id == buyer_id)
            .order_by(Orders.timestamp.desc())
            .limit(1)
        ).scalar_one_or_none()

        # 確認使用者是否有訂單
        if last_timestamp is None:
            return jsonify({
                "success": True,
                "message": "目前沒有訂單紀錄",
                "timestamp": None,
                "meals": []
            }), 200

        # 查詢符合 (buyer_id, timestamp) 的所有訂單
        orders = db.session.execute(
            select(Orders)
            .where(
                Orders.buyer_id == buyer_id,
                Orders.timestamp == last_timestamp
            )
            .order_by(Orders.order_id)
        ).scalars().all()

        return jsonify({
            "success": True,
            "message": "取得最近一次訂單成功",
            "timestamp": last_timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "meals": [
                {
                    "order_id": order.order_id,
                    "meal_id": order.meal_id,
                    "meal_name": order.meal.meal_name,
                    "quantity": order.quantity,
                    "price": order.meal.price,
                    "note": order.note,
                    "order_state": order.order_state.value
                }
                for order in orders
            ]
        }), 200

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(e, "取得最近一次訂單失敗")

# 取消訂單(cancelled) (使用者登入功能)
@app.post("/api/cancel_order")
@jwt_required()
def cancel_order():

    try:
        buyer_id = int(get_jwt_identity())
    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "JWT 使用者 ID 格式錯誤"
        }), 401

    buyer_id, err = utils.validate_positive_int(
        buyer_id, "buyer_id"
    )
    if err:
        return err

    data, notJsonError = utils.get_json_object()
    if notJsonError:
        return notJsonError

    timestamp, err = utils.validate_timestamp(
        data.get("timestamp")
    )
    if err:
        return err

    try:
        # 鎖定所有對應訂單
        orders = db.session.execute(
            select(Orders)
            .where(
                Orders.buyer_id == buyer_id,
                Orders.timestamp == timestamp
            )
            .order_by(Orders.order_id)
            .with_for_update()
        ).scalars().all()

        if not orders:
            return jsonify({
                "success": False,
                "message": "找不到符合條件的訂單"
            }), 404

        # 確認所有訂單都可以取消
        if any(
            order.order_state in (
                OrderState.COMPLETED,
                OrderState.CANCELLED
            )
            for order in orders
        ):
            return jsonify({
                "success": False,
                "message": "訂單已完成或已取消，無法取消"
            }), 409

        for order in orders:
            order.order_state = OrderState.CANCELLED

        response = {
            "success": True,
            "message": "訂單取消成功",
            "buyer_id": buyer_id,
            "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "cancelled_orders": [
                {
                    "order_id": order.order_id,
                    "meal_id": order.meal_id,
                    "quantity": order.quantity,
                    "order_state": order.order_state.value
                }
                for order in orders
            ]
        }

        db.session.commit()

        return jsonify(response), 200

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(e, "取消訂單失敗")

# 刪除訂單 (管理者身分驗證)
@app.delete("/api/delete_order")
@admin_required()
def delete_order():

    data, err = utils.get_json_object()
    if err:
        return err

    buyer_id = data.get("buyer_id")
    timestamp = data.get("timestamp")

    buyer_id, err = utils.validate_positive_int(
        buyer_id, "buyer_id"
    )
    if err:
        return err

    timestamp, err = utils.validate_timestamp(timestamp)
    if err:
        return err

    try:
        # 先鎖定 Delivery
        delivery = db.session.execute(
            select(Delivery)
            .where(
                Delivery.buyer_id == buyer_id,
                Delivery.timestamp == timestamp
            )
            .with_for_update()
        ).scalar_one_or_none()

        # 再鎖定 Orders
        orders = db.session.execute(
            select(Orders)
            .where(
                Orders.buyer_id == buyer_id,
                Orders.timestamp == timestamp
            )
            .order_by(Orders.order_id)
            .with_for_update()
        ).scalars().all()

        deleted_count = len(orders)

        if delivery is not None:
            db.session.delete(delivery)

        # 先鎖定 QR Code
        qr_codes = db.session.execute(
            select(OrderQRCode)
            .where(
                OrderQRCode.buyer_id == buyer_id,
                OrderQRCode.timestamp == timestamp
            )
            .with_for_update()
        ).scalars().all()

        # 刪除 QR Code
        for qr_code in qr_codes:
            db.session.delete(qr_code)

        for order in orders:
            db.session.delete(order)

        db.session.commit()

        return jsonify({
            "success": True,
            "message": "訂單刪除成功",
            "deleted_count": deleted_count
        }), 200

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(
            e, "刪除訂單時發生錯誤"
        )

# 接單(processing) (使用者登入功能)
@app.post("/api/process_order")
@jwt_required()
def process_order():

    # 從 JWT 取得承接者 ID
    try:
        deliverer_id = int(get_jwt_identity())
    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "message": "JWT 使用者 ID 格式錯誤"
        }), 401

    deliverer_id, err = utils.validate_positive_int(
        deliverer_id, "deliverer_id"
    )
    if err:
        return err

    data, notJsonError = utils.get_json_object()
    if notJsonError:
        return notJsonError

    buyer_id, err = utils.validate_positive_int(
        data.get("buyer_id"), "buyer_id"
    )
    if err:
        return err

    timestamp, err = utils.validate_timestamp(
        data.get("timestamp")
    )
    if err:
        return err

    try:
        # 確認承接者是否存在
        deliverer = db.session.get(Users, deliverer_id)

        if deliverer is None:
            return jsonify({
                "success": False,
                "message": "使用者不存在"
            }), 404

        # 先鎖定 Delivery
        delivery = db.session.execute(
            select(Delivery)
            .where(
                Delivery.buyer_id == buyer_id,
                Delivery.timestamp == timestamp
            )
            .with_for_update()
        ).scalar_one_or_none()

        if delivery is None:
            return jsonify({
                "success": False,
                "message": "找不到對應的外送資料"
            }), 404

        # 確認尚未被其他使用者承接
        if delivery.deliverer_id is not None:
            return jsonify({
                "success": False,
                "message": "此訂單已被其他使用者承接"
            }), 409

        # 鎖定所有訂單
        orders = db.session.execute(
            select(Orders)
            .where(
                Orders.buyer_id == buyer_id,
                Orders.timestamp == timestamp
            )
            .order_by(Orders.order_id)
            .with_for_update()
        ).scalars().all()

        if not orders:
            return jsonify({
                "success": False,
                "message": "找不到對應的訂單"
            }), 404

        # 確認所有訂單均為 PENDING
        if any(
            order.order_state != OrderState.PENDING
            for order in orders
        ):
            return jsonify({
                "success": False,
                "message": "訂單狀態不允許承接"
            }), 409

        # 修改訂單狀態
        for order in orders:
            order.order_state = OrderState.PROCESSING

        # 指派承接者
        delivery.deliverer_id = deliverer_id

        response = {
            "success": True,
            "message": "成功承接訂單",
            "buyer_id": buyer_id,
            "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "deliverer_id": deliverer_id,
            "processed_orders": len(orders)
        }

        db.session.commit()

        return jsonify(response), 200

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(
            e, "承接訂單時發生錯誤"
        )

# 完成訂單(completed) (外送員登入功能)
@app.post("/api/complete_order")
@jwt_required()
def complete_order():

    # 從 JWT 取得 deliverer_id
    try:
        deliverer_id = int(get_jwt_identity())
    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "JWT 使用者 ID 格式錯誤"
        }), 401

    data, error = utils.get_json_object()

    if error:
        return error

    buyer_id = data.get("buyer_id")
    timestamp = data.get("timestamp")

    # 驗證 buyer_id
    buyer_id, notPositiveNumErr = utils.validate_positive_int(
        buyer_id, "buyer_id"
    )

    if notPositiveNumErr:
        return notPositiveNumErr

    # 驗證 timestamp
    timestamp, timestampTypeErr = utils.validate_timestamp(timestamp)

    if timestampTypeErr:
        return timestampTypeErr

    try:
        # 確認 JWT 使用者是否存在
        deliverer = db.session.get(Users, deliverer_id)

        if deliverer is None:
            return jsonify({
                "success": False,
                "message": "外送員不存在"
            }), 404

        # 查詢對應的 Delivery
        delivery = db.session.get(
            Delivery,
            (buyer_id, timestamp)
        )

        if delivery is None:
            return jsonify({
                "success": False,
                "message": "找不到對應的 Delivery 訂單"
            }), 404

        # 確認 JWT 的 deliverer_id 是否與接單外送員相同
        if delivery.deliverer_id != deliverer_id:
            return jsonify({
                "success": False,
                "message": "您不是此訂單的接單外送員"
            }), 403

        # 查詢符合 buyer_id 和 timestamp 的所有訂單
        orders = db.session.execute(
            select(Orders).where(
                Orders.buyer_id == buyer_id,
                Orders.timestamp == timestamp
            )
        ).scalars().all()

        if not orders:
            return jsonify({
                "success": False,
                "message": "找不到符合條件的訂單"
            }), 404

        # 確認訂單狀態是否允許進入 COMPLETED
        invalid_orders = [
            order for order in orders
            if order.order_state is not OrderState.PROCESSING
        ]

        if invalid_orders:
            return jsonify({
                "success": False,
                "message": "訂單無法完成",
                "invalid_orders": [
                    {
                        "order_id": order.order_id,
                        "order_state": order.order_state.value
                    }
                    for order in invalid_orders
                ]
            }), 409

        # 將所有符合條件的訂單狀態修改為 COMPLETED
        for order in orders:
            order.order_state = OrderState.COMPLETED

        db.session.commit()

        return jsonify({
            "success": True,
            "message": "訂單完成",
            "buyer_id": buyer_id,
            "deliverer_id": deliverer_id,
            "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "completed_orders": [
                {
                    "order_id": order.order_id,
                    "meal_id": order.meal_id,
                    "quantity": order.quantity,
                    "order_state": order.order_state.value
                }
                for order in orders
            ]
        }), 200

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(e, "完成訂單失敗")

# 棄單（外送員放棄承接）
@app.post("/api/abandon_order")
@jwt_required()
def abandon_order():

    # 從 JWT 取得 deliverer_id
    try:
        deliverer_id = int(get_jwt_identity())
    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "JWT 使用者 ID 格式錯誤"
        }), 401

    # 取得 JSON
    data, error = utils.get_json_object()
    if error:
        return error

    # 取得 buyer_id
    buyer_id = data.get("buyer_id")

    buyer_id, err = utils.validate_positive_int(
        buyer_id, "buyer_id"
    )
    if err:
        return err

    # 取得 timestamp
    timestamp = data.get("timestamp")

    timestamp, err = utils.validate_timestamp(timestamp)
    if err:
        return err

    try:
        # 確認外送員是否存在
        deliverer = db.session.get(Users, deliverer_id)

        if deliverer is None:
            return jsonify({
                "success": False,
                "message": "外送員不存在"
            }), 404

        # 鎖定對應的 Delivery
        delivery = db.session.execute(
            select(Delivery)
            .where(
                Delivery.buyer_id == buyer_id,
                Delivery.timestamp == timestamp
            )
            .with_for_update()
        ).scalar_one_or_none()

        if delivery is None:
            return jsonify({
                "success": False,
                "message": "找不到對應的外送紀錄"
            }), 404

        # 確認目前外送員是否為該筆訂單的接單者
        if delivery.deliverer_id != deliverer_id:
            return jsonify({
                "success": False,
                "message": "您不是此訂單的接單外送員"
            }), 403

        # 鎖定符合 buyer_id 和 timestamp 的所有訂單
        orders = db.session.execute(
            select(Orders)
            .where(
                Orders.buyer_id == buyer_id,
                Orders.timestamp == timestamp
            )
            .with_for_update()
        ).scalars().all()

        if not orders:
            return jsonify({
                "success": False,
                "message": "找不到符合條件的訂單"
            }), 404

        # 確認所有訂單狀態都是 PROCESSING
        if not all(
            order.order_state == OrderState.PROCESSING
            for order in orders
        ):
            return jsonify({
                "success": False,
                "message": "只有所有訂單狀態皆為 PROCESSING 時，才能放棄承接",
                "order_statees": [
                    {
                        "order_id": order.order_id,
                        "order_state": order.order_state.value
                    }
                    for order in orders
                ]
            }), 409

        # 將所有訂單狀態改回 PENDING
        for order in orders:
            order.order_state = OrderState.PENDING

        # 清除外送員 ID
        delivery.deliverer_id = None

        # 保存更新後的訂單資料
        updated_orders = [
            {
                "order_id": order.order_id,
                "meal_id": order.meal_id,
                "quantity": order.quantity,
                "order_state": order.order_state.value
            }
            for order in orders
        ]

        # 一次提交所有修改
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "已放棄承接訂單",
            "buyer_id": buyer_id,
            "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "deliverer_id": None,
            "updated_orders": updated_orders
        }), 200

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(e, "放棄承接訂單失敗")

# 新增餐廳評論 (使用者登入功能)
@app.post("/api/new_restaurants_reviews")
@jwt_required()
def new_restaurants_reviews():

    # 從 JWT 取得 user_id
    try:
        user_id = int(get_jwt_identity())
    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "JWT 使用者 ID 格式錯誤"
        }), 401
    
    data = request.get_json(silent=True)
    # 確認收到的是 JSON 物件
    data, error = utils.get_json_object()
    if error:
        return error

    # 確認必要欄位是否存在
    required_fields = ["restaurants_id", "stars"]

    if any(field not in data for field in required_fields):
        return jsonify({
            "success": False,
            "message": "缺少必要欄位（restaurants_id, user_id, stars）"
        }), 400

    restaurants_id = data.get("restaurants_id")
    stars = data.get("stars")

    # 驗證 restaurants_id
    restaurants_id, notPositiveNumErr = utils.validate_positive_int(restaurants_id,"restaurants_id")
    if notPositiveNumErr:
        return notPositiveNumErr

    # 驗證 user_id
    user_id, notPositiveNumErr = utils.validate_positive_int(user_id,"user_id")
    if notPositiveNumErr:
        return notPositiveNumErr

    # 驗證 stars
    try:
        stars = int(data["stars"])

        if isinstance(data["stars"], bool) or stars < 1 or stars > 5:
            raise ValueError

    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "stars 必須是 1～5 的整數"
        }), 400

    # 驗證 comment
    comment = data.get("comment")

    if comment is not None and not isinstance(comment, str):
        return jsonify({
            "success": False,
            "message": "comment 必須是字串"
        }), 400

    try:
        # 確認餐廳是否存在
        restaurant = db.session.get(Restaurants, restaurants_id)

        if restaurant is None:
            return jsonify({
                "success": False,
                "message": "找不到指定的餐廳"
            }), 404

        # 確認使用者是否存在
        user = db.session.get(Users, user_id)

        if user is None:
            return jsonify({
                "success": False,
                "message": "找不到指定的使用者"
            }), 404

        # 建立評論（去掉毫秒，和回傳的時間一致）
        timestamp = datetime.now().replace(microsecond=0)

        new_review = RestaurantReviews(
            restaurant_id=restaurants_id,
            user_id=user_id,
            timestamp=timestamp,
            stars=stars,
            comment=comment
        )

        db.session.add(new_review)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "新增餐廳評論成功",
            "review": {
                "restaurants_id": restaurants_id,
                "user_id": user_id,
                "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                "stars": stars,
                "comment": comment
            }
        }), 201

    except IntegrityError:
        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "新增評論失敗，可能存在重複的評論主鍵"
        }), 409

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(e, "新增餐廳評論失敗")

# 查詢餐廳評論
@app.post("/api/view_restaurants_reviews")
def view_restaurants_reviews():

    data, notJsonError = utils.get_json_object()

    if notJsonError:
        return notJsonError

    # 驗證 restaurant_id
    restaurant_id = data.get("restaurant_id")
    restaurant_id, err = utils.validate_positive_int(
        restaurant_id,
        "restaurant_id"
    )

    if err:
        return err

    try:
        # 確認餐廳是否存在
        restaurant = db.session.get(Restaurants, restaurant_id)

        if restaurant is None:
            return jsonify({
                "success": False,
                "message": "找不到此餐廳"
            }), 404

        # 查詢該餐廳的所有評論
        reviews = db.session.execute(
            select(RestaurantReviews)
            .where(
                RestaurantReviews.restaurant_id == restaurant_id
            )
            .order_by(RestaurantReviews.timestamp.desc())
        ).scalars().all()

        # 整理評論資料
        reviews_data = []

        for review in reviews:
            reviews_data.append({
                "user_id": review.user_id,
                "timestamp": review.timestamp.strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "stars": review.stars,
                "comment": review.comment
            })

        return jsonify({
            "success": True,
            "message": "查詢餐廳評論成功",
            "restaurant_id": restaurant_id,
            "restaurant_name": restaurant.restaurant_name,
            "review_count": len(reviews_data),
            "reviews": reviews_data
        }), 200

    except Exception as e:
        return utils.general_exception_log(e, "查詢餐廳評論失敗")

# 發送訊息
@app.post("/api/post_msg")
@jwt_required()
def post_msg():
    
    data, notJsonError = utils.get_json_object()

    if notJsonError:
        return notJsonError

    # 從 JWT 取得 sender_id
    try:
        sender_id = int(get_jwt_identity())
    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "JWT 使用者 ID 格式錯誤"
        }), 401

    receiver_id = data.get("receiver_id")
    msg = data.get("msg")

    # 驗證 receiver_id
    receiver_id, notPositiveNumErr = utils.validate_positive_int(
        receiver_id, "receiver_id"
    )

    if notPositiveNumErr:
        return notPositiveNumErr

    # 驗證 msg
    if not isinstance(msg, str) or not msg.strip():
        return jsonify({
            "success": False,
            "message": "msg 必須是非空字串"
        }), 400

    # 確認傳送者是否存在
    sender = db.session.get(Users, sender_id)

    if sender is None:
        return jsonify({
            "success": False,
            "message": "傳送者不存在"
        }), 404

    # 確認接收者是否存在
    receiver = db.session.get(Users, receiver_id)

    if receiver is None:
        return jsonify({
            "success": False,
            "message": "接收者不存在"
        }), 404

    # 不允許傳送訊息給自己
    if sender_id == receiver_id:
        return jsonify({
            "success": False,
            "message": "不能傳送訊息給自己"
        }), 400

    # 取得目前時間，精確到秒
    timestamp = datetime.now().replace(microsecond=0)

    # 建立訊息
    new_message = Messages(
        sender_id=sender_id,
        receiver_id=receiver_id,
        time_stamp=timestamp,
        msg=msg
    )

    try:
        db.session.add(new_message)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "訊息傳送成功",
            "chat_message": {
                "sender_id": sender_id,
                "receiver_id": receiver_id,
                "time_stamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                "msg": msg
            }
        }), 201

    except IntegrityError:
        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "訊息新增失敗，可能發生主鍵衝突"
        }), 409

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(e, "傳送訊息失敗")

# 查詢雙方所有聊天訊息
@app.post("/api/get_all_msg")
@jwt_required()
def get_all_msg():

    data, notJsonError = utils.get_json_object()

    if notJsonError:
        return notJsonError

    # 從 JWT 取得目前使用者 ID
    try:
        sender_id = int(get_jwt_identity())
    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "JWT 使用者 ID 格式錯誤"
        }), 401

    receiver_id = data.get("receiver_id")

    # 驗證 receiver_id
    receiver_id, notPositiveNumErr = utils.validate_positive_int(
        receiver_id, "receiver_id"
    )

    if notPositiveNumErr:
        return notPositiveNumErr

    try:
        # 確認目前使用者是否存在
        sender = db.session.get(Users, sender_id)

        if sender is None:
            return jsonify({
                "success": False,
                "message": "傳送者不存在"
            }), 404

        # 確認接收者是否存在
        receiver = db.session.get(Users, receiver_id)

        if receiver is None:
            return jsonify({
                "success": False,
                "message": "接收者不存在"
            }), 404

        # 查詢雙方互相傳送的所有訊息
        messages = db.session.execute(
            select(Messages)
            .where(
                or_(
                    and_(
                        Messages.sender_id == sender_id,
                        Messages.receiver_id == receiver_id
                    ),
                    and_(
                        Messages.sender_id == receiver_id,
                        Messages.receiver_id == sender_id
                    )
                )
            )
            .order_by(
                Messages.time_stamp.asc(),
                Messages.sender_id.asc()
            )
        ).scalars().all()

        return jsonify({
            "success": True,
            "message": "取得聊天紀錄成功",
            "sender_id": sender_id,
            "receiver_id": receiver_id,
            "messages": [
                {
                    "sender_id": message.sender_id,
                    "receiver_id": message.receiver_id,
                    "time_stamp": message.time_stamp.strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
                    "msg": message.msg
                }
                for message in messages
            ]
        }), 200

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(e, "查詢聊天紀錄失敗")

# 查詢最後一次發送的訊息
@app.post("/api/get_last_msg")
@jwt_required()
def get_last_msg():

    data, notJsonError = utils.get_json_object()

    if notJsonError:
        return notJsonError

    # 從 JWT 取得 sender_id
    try:
        sender_id = int(get_jwt_identity())
    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "JWT 使用者 ID 格式錯誤"
        }), 401

    receiver_id = data.get("receiver_id")

    # 驗證 receiver_id
    receiver_id, notPositiveNumErr = utils.validate_positive_int(
        receiver_id, "receiver_id"
    )

    if notPositiveNumErr:
        return notPositiveNumErr

    try:
        # 確認傳送者是否存在
        sender = db.session.get(Users, sender_id)

        if sender is None:
            return jsonify({
                "success": False,
                "message": "傳送者不存在"
            }), 404

        # 確認接收者是否存在
        receiver = db.session.get(Users, receiver_id)

        if receiver is None:
            return jsonify({
                "success": False,
                "message": "接收者不存在"
            }), 404

        # 查詢 sender 傳送給 receiver 的最新一筆訊息
        last_message = db.session.execute(
            select(Messages)
            .where(
                Messages.sender_id == sender_id,
                Messages.receiver_id == receiver_id
            )
            .order_by(Messages.time_stamp.desc())
            .limit(1)
        ).scalar_one_or_none()

        # 確認是否有訊息紀錄
        if last_message is None:
            return jsonify({
                "success": True,
                "message": "目前沒有訊息紀錄",
                "last_msg": None
            }), 200

        return jsonify({
            "success": True,
            "message": "取得最後一次訊息成功",
            "last_msg": {
                "sender_id": last_message.sender_id,
                "receiver_id": last_message.receiver_id,
                "time_stamp": last_message.time_stamp.strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "msg": last_message.msg
            }
        }), 200

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(e, "查詢最後一次訊息失敗")

# 創建錢包（一般使用者）
@app.post("/api/create_wallet")
@jwt_required()
def create_wallet():

    # 從 JWT 取得目前登入者的 user_id
    try:
        user_id = int(get_jwt_identity())
    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "message": "JWT 使用者身分格式錯誤"
        }), 401

    try:
        # 確認使用者是否存在
        user = db.session.get(Users, user_id)

        if user is None:
            return jsonify({
                "success": False,
                "message": "使用者不存在"
            }), 404

        # 確認是否已經有錢包
        existing_wallet = db.session.get(Wallet, user_id)

        if existing_wallet is not None:
            return jsonify({
                "success": False,
                "message": "此使用者已經有錢包"
            }), 409

        # 創建錢包，初始餘額為 0
        new_wallet = Wallet(
            user_id=user_id,
            balance=0
        )

        db.session.add(new_wallet)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "錢包創建成功",
            "wallet": {
                "user_id": new_wallet.user_id,
                "balance": str(new_wallet.balance)
            }
        }), 201

    except IntegrityError:
        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "錢包創建失敗，可能是錢包已存在或使用者資料異常"
        }), 409

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(e, "創建錢包失敗")

# 查詢錢包金額
@app.get("/api/view_wallet")
@jwt_required()
def view_wallet():

    try:
        # 從 JWT 取得使用者 ID
        try:
            user_id = int(get_jwt_identity())
        except (ValueError, TypeError):
            return jsonify({
                "success": False,
                "message": "JWT 使用者 ID 格式錯誤"
            }), 401

        # 確認使用者是否存在
        user = db.session.get(Users, user_id)

        if user is None:
            return jsonify({
                "success": False,
                "message": "使用者不存在"
            }), 404

        # 查詢錢包
        wallet = db.session.get(Wallet, user_id)

        if wallet is None:
            return jsonify({
                "success": False,
                "message": "使用者尚未建立錢包"
            }), 404

        return jsonify({
            "success": True,
            "message": "查詢錢包成功",
            "wallet": {
                "user_id": wallet.user_id,
                "balance": str(wallet.balance)
            }
        }), 200

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(e, "查詢錢包失敗")

# 儲值
@app.post("/api/add_money")
@admin_required()
def add_money():

    data, notJsonError = utils.get_json_object()

    if notJsonError:
        return notJsonError

    user_id = data.get("user_id")
    user_id, err = utils.validate_positive_int(user_id, "user_id")

    if err:
        return err

    # 驗證儲值金額
    amount = data.get("amount")

    if isinstance(amount, bool) or amount is None:
        return jsonify({
            "success": False,
            "message": "amount 格式錯誤"
        }), 400

    try:
        amount = Decimal(str(amount))
    except (InvalidOperation, ValueError):
        return jsonify({
            "success": False,
            "message": "amount 必須是有效的數字"
        }), 400

    if not amount.is_finite() or amount <= 0:
        return jsonify({
            "success": False,
            "message": "儲值金額必須大於 0"
        }), 400

    # 限制最多兩位小數
    if amount != amount.quantize(Decimal("0.01")):
        return jsonify({
            "success": False,
            "message": "儲值金額最多只能有兩位小數"
        }), 400

    try:
        # 確認使用者是否存在
        user = db.session.get(Users, user_id)

        if user is None:
            return jsonify({
                "success": False,
                "message": "使用者不存在"
            }), 404

        # 使用 SQL UPDATE 原子性增加餘額
        result = db.session.execute(
            update(Wallet)
            .where(Wallet.user_id == user_id)
            .values(balance=Wallet.balance + amount)
        )

        if result.rowcount == 0:
            return jsonify({
                "success": False,
                "message": "此使用者尚未建立錢包"
            }), 404

        db.session.commit()

        # 重新取得更新後的錢包餘額
        wallet = db.session.get(Wallet, user_id)

        return jsonify({
            "success": True,
            "message": "儲值成功",
            "wallet": {
                "user_id": wallet.user_id,
                "balance": str(wallet.balance),
                "added_amount": str(amount)
            }
        }), 200

    except IntegrityError:
        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "儲值失敗，資料庫完整性錯誤"
        }), 409

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(e, "儲值失敗")

# 創建、查詢 QR code token
@app.post("/api/get_order_QRcode")
@jwt_required()
def view_order_QRcode():

    data, notJsonError = utils.get_json_object()

    if notJsonError:
        return notJsonError

    # 從 JWT 取得 buyer_id
    try:
        buyer_id = int(get_jwt_identity())
    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "JWT 使用者 ID 格式錯誤"
        }), 401

    # 取得 timestamp
    timestamp = data.get("timestamp")

    if not isinstance(timestamp, str):
        return jsonify({
            "success": False,
            "message": "timestamp 格式錯誤"
        }), 400

    try:
        timestamp = datetime.strptime(
            timestamp,
            "%Y-%m-%d %H:%M:%S"
        )
    except ValueError:
        return jsonify({
            "success": False,
            "message": "timestamp 格式錯誤，請使用 YYYY-MM-DD HH:MM:SS"
        }), 400

    try:
        # 確認 Delivery 是否存在
        delivery = db.session.get(
            Delivery,
            (buyer_id, timestamp)
        )

        if delivery is None:
            return jsonify({
                "success": False,
                "message": "找不到對應的 Delivery 訂單"
            }), 404

        # 查詢是否已經存在 QR code
        qr_code = db.session.get(
            OrderQRCode,
            (buyer_id, timestamp)
        )

        # 如果不存在，創建新的 QR code token
        if qr_code is None:

            qr_token = secrets.token_urlsafe(32)

            qr_code = OrderQRCode(
                buyer_id=buyer_id,
                timestamp=timestamp,
                qr_token=qr_token
            )

            db.session.add(qr_code)

            try:
                db.session.commit()

            except IntegrityError:
                db.session.rollback()

                # 可能是同時有其他請求建立了相同訂單的 QR code
                qr_code = db.session.get(
                    OrderQRCode,
                    (buyer_id, timestamp)
                )

                if qr_code is None:
                    raise

        return jsonify({
            "success": True,
            "message": "取得 QR code token 成功",
            "qr_code": {
                "buyer_id": qr_code.buyer_id,
                "timestamp": qr_code.timestamp.strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "qr_token": qr_code.qr_token
            }
        }), 200

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(e, "創建或查詢 QR code 失敗")

# 查詢訂單時限
@app.post("/api/view_order_deadline")
def view_order_deadline():

    data, notJsonError = utils.get_json_object()

    if notJsonError:
        return notJsonError

    # 驗證 buyer_id
    buyer_id = data.get("buyer_id")
    buyer_id, err = utils.validate_positive_int(
        buyer_id,
        "buyer_id"
    )

    if err:
        return err

    # 驗證 timestamp
    timestamp_value = data.get("timestamp")

    if not isinstance(timestamp_value, str):
        return jsonify({
            "success": False,
            "message": "timestamp 格式錯誤"
        }), 400

    try:
        timestamp = datetime.strptime(
            timestamp_value,
            "%Y-%m-%d %H:%M:%S"
        )
    except ValueError:
        return jsonify({
            "success": False,
            "message": "timestamp 格式錯誤，請使用 YYYY-MM-DD HH:MM:SS"
        }), 400

    try:
        # 查詢訂單時限
        order_deadline = db.session.get(
            OrderDeadline,
            (buyer_id, timestamp)
        )

        if order_deadline is None:
            return jsonify({
                "success": False,
                "message": "找不到此訂單的時限紀錄"
            }), 404

        return jsonify({
            "success": True,
            "message": "查詢訂單時限成功",
            "order_deadline": {
                "buyer_id": order_deadline.buyer_id,
                "timestamp": order_deadline.timestamp.strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "deadline": order_deadline.deadline.strftime(
                    "%Y-%m-%d %H:%M:%S"
                )
            }
        }), 200

    except Exception as e:
        return utils.general_exception_log(e, "查詢訂單時限失敗")

# 設定訂單時限（使用者身分驗證）
@app.post("/api/set_order_deadline")
@jwt_required()
def set_order_deadline():

    data, notJsonError = utils.get_json_object()

    if notJsonError:
        return notJsonError

    # 從 JWT 取得 buyer_id
    try:
        buyer_id = int(get_jwt_identity())
    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "JWT 使用者 ID 格式錯誤"
        }), 401

    # 驗證 timestamp
    timestamp_value = data.get("timestamp")

    if not isinstance(timestamp_value, str):
        return jsonify({
            "success": False,
            "message": "timestamp 格式錯誤"
        }), 400

    try:
        timestamp = datetime.strptime(
            timestamp_value,
            "%Y-%m-%d %H:%M:%S"
        )
    except ValueError:
        return jsonify({
            "success": False,
            "message": "timestamp 格式錯誤，請使用 YYYY-MM-DD HH:MM:SS"
        }), 400

    # 驗證 deadline
    deadline_value = data.get("deadline")

    if not isinstance(deadline_value, str):
        return jsonify({
            "success": False,
            "message": "deadline 格式錯誤"
        }), 400

    try:
        deadline = datetime.strptime(
            deadline_value,
            "%Y-%m-%d %H:%M:%S"
        )
    except ValueError:
        return jsonify({
            "success": False,
            "message": "deadline 格式錯誤，請使用 YYYY-MM-DD HH:MM:SS"
        }), 400

    # 確認 deadline 至少比現在晚五分鐘
    current_time = datetime.now()

    if deadline < current_time + timedelta(minutes=5):
        return jsonify({
            "success": False,
            "message": "訂單截止時間必須至少晚於目前時間五分鐘"
        }), 400

    try:
        # 確認 Delivery 是否存在
        delivery = db.session.get(
            Delivery,
            (buyer_id, timestamp)
        )

        if delivery is None:
            return jsonify({
                "success": False,
                "message": "找不到對應的 Delivery 訂單"
            }), 404

        # 查詢目前是否已有訂單時限
        order_deadline = db.session.get(
            OrderDeadline,
            (buyer_id, timestamp)
        )

        # 已存在則更新，否則新增
        if order_deadline is not None:
            order_deadline.deadline = deadline
        else:
            order_deadline = OrderDeadline(
                buyer_id=buyer_id,
                timestamp=timestamp,
                deadline=deadline
            )
            db.session.add(order_deadline)

        db.session.commit()

        return jsonify({
            "success": True,
            "message": "訂單時限設定成功",
            "order_deadline": {
                "buyer_id": buyer_id,
                "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                "deadline": deadline.strftime("%Y-%m-%d %H:%M:%S")
            }
        }), 200

    except IntegrityError:
        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "設定訂單時限失敗，資料庫完整性錯誤"
        }), 409

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(e, "設定訂單時限失敗")

# 結算訂單 (使用者登入功能)
@app.post("/api/delivery_payment")
@jwt_required()
def delivery_payment():

    # 從 JWT 取得付款者 ID
    try:
        deliverer_id = int(get_jwt_identity())
    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "JWT 使用者 ID 格式錯誤"
        }), 401

    deliverer_id, err = utils.validate_positive_int(
        deliverer_id, "deliverer_id"
    )
    if err:
        return err

    data, notJsonError = utils.get_json_object()
    if notJsonError:
        return notJsonError

    # 取得 QR code token
    qr_token = data.get("qr_token")

    if not isinstance(qr_token, str) or not qr_token.strip():
        return jsonify({
            "success": False,
            "message": "qr_token 格式錯誤"
        }), 400

    qr_token = qr_token.strip()

    try:
        # 確認付款者是否存在
        deliverer = db.session.get(Users, deliverer_id)

        if deliverer is None:
            return jsonify({
                "success": False,
                "message": "使用者不存在"
            }), 404

        # 鎖定 QR Code，避免同一 token 被重複結算
        qr_code = db.session.execute(
            select(OrderQRCode)
            .where(OrderQRCode.qr_token == qr_token)
            .with_for_update()
        ).scalar_one_or_none()

        if qr_code is None:
            return jsonify({
                "success": False,
                "message": "QR code token 不存在或已使用"
            }), 404

        buyer_id = qr_code.buyer_id
        timestamp = qr_code.timestamp

        # 避免買家與承接者為同一人
        if buyer_id == deliverer_id:
            return jsonify({
                "success": False,
                "message": "買家不能結算自己的訂單"
            }), 400

        # 鎖定 Delivery
        delivery = db.session.execute(
            select(Delivery)
            .where(
                Delivery.buyer_id == buyer_id,
                Delivery.timestamp == timestamp
            )
            .with_for_update()
        ).scalar_one_or_none()

        if delivery is None:
            return jsonify({
                "success": False,
                "message": "找不到對應的 Delivery 訂單"
            }), 404

        # 確認目前使用者為該筆訂單的承接者
        if delivery.deliverer_id != deliverer_id:
            return jsonify({
                "success": False,
                "message": "您不是此訂單的承接者"
            }), 403

        # 鎖定訂單餐點
        orders = db.session.execute(
            select(Orders)
            .where(
                Orders.buyer_id == buyer_id,
                Orders.timestamp == timestamp
            )
            .order_by(Orders.order_id)
            .with_for_update()
        ).scalars().all()

        if not orders:
            return jsonify({
                "success": False,
                "message": "找不到對應的訂單餐點"
            }), 404

        # 確認所有訂單均為 PROCESSING
        if any(
            order.order_state != OrderState.PROCESSING
            for order in orders
        ):
            return jsonify({
                "success": False,
                "message": "訂單狀態異常或已經完成結算"
            }), 409

        # 計算餐點總價
        meals_cost = sum(
            order.meal.price * order.quantity
            for order in orders
        )

        # 外送費
        delivery_fee = Decimal("10.00")

        # 訂單總額
        total_cost = Decimal(meals_cost) + delivery_fee

        # 固定順序鎖定 Wallet，降低 Deadlock 風險
        wallet_ids = sorted([buyer_id, deliverer_id])

        wallets = {}

        for user_id in wallet_ids:

            wallet = db.session.execute(
                select(Wallet)
                .where(Wallet.user_id == user_id)
                .with_for_update()
            ).scalar_one_or_none()

            if wallet is None:
                return jsonify({
                    "success": False,
                    "message": f"使用者 {user_id} 尚未建立錢包"
                }), 404

            wallets[user_id] = wallet

        buyer_wallet = wallets[buyer_id]
        deliverer_wallet = wallets[deliverer_id]

        # 確認買家餘額足夠
        if buyer_wallet.balance < total_cost:
            return jsonify({
                "success": False,
                "message": "買家錢包餘額不足",
                "wallet_balance": str(buyer_wallet.balance),
                "total_cost": str(total_cost)
            }), 400

        # 扣除買家錢包金額
        buyer_wallet.balance -= total_cost

        # 增加承接者錢包金額
        deliverer_wallet.balance += total_cost

        # 更新訂單狀態
        for order in orders:
            order.order_state = OrderState.COMPLETED

        # 刪除已使用的 QR Code
        db.session.delete(qr_code)

        # 保存提交前的錢包餘額
        buyer_balance = buyer_wallet.balance
        deliverer_balance = deliverer_wallet.balance

        # 建立 response
        response = {
            "success": True,
            "message": "訂單結算成功",
            "order": {
                "buyer_id": buyer_id,
                "deliverer_id": deliverer_id,
                "timestamp": timestamp.strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "meals_cost": str(meals_cost),
                "delivery_fee": str(delivery_fee),
                "total_cost": str(total_cost)
            },
            "wallets": {
                "buyer_balance": str(buyer_balance),
                "deliverer_balance": str(deliverer_balance)
            }
        }

        # 一次提交所有變更
        db.session.commit()

        return jsonify(response), 200

    except IntegrityError:
        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "訂單結算失敗，資料庫完整性錯誤"
        }), 409

    except Exception as e:
        db.session.rollback()
        return utils.general_exception_log(e, "訂單結算失敗")
    
# 檢查訂單期限
def check_expired_orders():

    # 目前時間精確到秒
    current_time = datetime.now().replace(microsecond=0)

    try:
        # 1. 找出所有已過期的訂單時限，並鎖定資料列
        expired_deadlines = db.session.execute(
            select(OrderDeadline)
            .where(
                OrderDeadline.deadline <= current_time
            )
            .with_for_update()
        ).scalars().all()

        cancelled_orders = 0
        deleted_deadlines = 0
        retained_deadlines = 0

        # 2. 逐筆檢查過期訂單
        for deadline_record in expired_deadlines:

            buyer_id = deadline_record.buyer_id
            timestamp = deadline_record.timestamp

            # 3. 鎖定對應的 Delivery
            delivery = db.session.execute(
                select(Delivery)
                .where(
                    Delivery.buyer_id == buyer_id,
                    Delivery.timestamp == timestamp
                )
                .with_for_update()
            ).scalar_one_or_none()

            # 4. 查詢並鎖定訂單品項
            orders = db.session.execute(
                select(Orders)
                .where(
                    Orders.buyer_id == buyer_id,
                    Orders.timestamp == timestamp
                )
                .with_for_update()
            ).scalars().all()

            # 5. 判斷是否需要保留 OrderDeadline
            has_deliverer = (
                delivery is not None
                and delivery.deliverer_id is not None
            )

            all_processing = (
                len(orders) > 0
                and all(
                    order.order_state == OrderState.PROCESSING
                    for order in orders
                )
            )

            # 有外送員承接，且所有訂單都是 PROCESSING
            if has_deliverer and all_processing:
                retained_deadlines += 1
                continue

            # 6. 沒有外送員承接，且有訂單時，取消所有訂單品項
            if not has_deliverer and orders:

                for order in orders:
                    order.order_state = OrderState.CANCELLED

                cancelled_orders += len(orders)

            # 7. 其他情況均刪除 OrderDeadline
            db.session.delete(deadline_record)
            deleted_deadlines += 1

        # 8. 提交所有變更
        db.session.commit()

        return {
            "success": True,
            "message": "過期訂單檢查完成",
            "cancelled_orders": cancelled_orders,
            "deleted_deadlines": deleted_deadlines,
            "retained_deadlines": retained_deadlines
        }

    except Exception as e:
        db.session.rollback()
        utils.general_exception_log(e, "檢查過期訂單時發生錯誤")

        return {
            "success": False,
            "message": "檢查過期訂單時發生錯誤"
        }
    
# 檢查 JWT 是否已經被撤銷
@jwt.token_in_blocklist_loader
def check_if_token_revoked(jwt_header, jwt_payload):

    jti = jwt_payload["jti"]

    # 查詢 JWT 黑名單
    token = db.session.get(JWTBlocklist, jti)

    # True 代表已撤銷
    return token is not None

# 清除已過期的 JWT 黑名單紀錄
def clean_expired_jwt_blocklist():

    try:
        current_timestamp = int(datetime.now().replace(microsecond=0).timestamp())
        print("jwt timestamp:", current_timestamp)
        deleted_count = db.session.query(
            JWTBlocklist
        ).filter(
            JWTBlocklist.expires_at < current_timestamp
        ).delete(synchronize_session=False)

        db.session.commit()

        print(f"已清除 {deleted_count} 筆過期 JWT 紀錄")

    except Exception as e:
        db.session.rollback()
        traceback.print_exc()

if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    app.run(debug=True, port=5000)