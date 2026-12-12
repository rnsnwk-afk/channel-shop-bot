"""Telegram channel catalog with order confirmation and manual fulfillment."""

from __future__ import annotations

import json
import os
import sqlite3
import time
import traceback
import uuid
from contextlib import contextmanager
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.environ.get("ADMIN_ID", "83312484"))
CURRENCY = os.environ.get("CURRENCY", "₽")
DB_PATH = Path(os.environ.get("SHOP_DB", "shop.sqlite3"))
API_ROOT = f"https://api.telegram.org/bot{BOT_TOKEN}"
BOT_USERNAME = ""

DEFAULT_CATEGORIES = (
    ("accounts", "Аккаунты Telegram"),
    ("channels", "Каналы с Premium"),
    ("stars_buy", "Купить Stars"),
    ("stars_sell", "Продать Stars"),
    ("ads", "Рекламное размещение"),
)


@contextmanager
def db_session():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with db_session() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category_id INTEGER NOT NULL REFERENCES categories(id),
                name TEXT NOT NULL,
                price_cents INTEGER NOT NULL DEFAULT 0,
                description TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT NOT NULL DEFAULT '',
                product_name TEXT NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 1,
                unit_price_cents INTEGER NOT NULL DEFAULT 0,
                contact TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'new',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS confirmations (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        # Migrate databases created by the earlier catalog-only version.
        product_columns = {row["name"] for row in conn.execute("PRAGMA table_info(products)")}
        if "stock" not in product_columns:
            conn.execute("ALTER TABLE products ADD COLUMN stock INTEGER NOT NULL DEFAULT 0")
        order_columns = {row["name"] for row in conn.execute("PRAGMA table_info(orders)")}
        if "product_id" not in order_columns:
            conn.execute("ALTER TABLE orders ADD COLUMN product_id INTEGER NOT NULL DEFAULT 0")
        if "full_name" not in order_columns:
            conn.execute("ALTER TABLE orders ADD COLUMN full_name TEXT NOT NULL DEFAULT ''")
        for code, name in DEFAULT_CATEGORIES:
            conn.execute(
                "INSERT OR IGNORE INTO categories(code, name) VALUES (?, ?)",
                (code, name),
            )


def api_call(method: str, params: dict | None = None, timeout: int = 45):
    request = Request(
        f"{API_ROOT}/{method}",
        data=json.dumps(params or {}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Telegram API HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Telegram API connection error: {exc}") from exc
    if not result.get("ok"):
        raise RuntimeError(f"Telegram API error: {result}")
    return result.get("result")


def send_message(chat_id: int | str, text: str, reply_markup: dict | None = None) -> dict:
    params: dict = {"chat_id": chat_id, "text": text}
    if reply_markup is not None:
        params["reply_markup"] = reply_markup
    return api_call("sendMessage", params)


def edit_message(chat_id: int | str, message_id: int, text: str, reply_markup: dict | None = None):
    params: dict = {"chat_id": chat_id, "message_id": message_id, "text": text}
    if reply_markup is not None:
        params["reply_markup"] = reply_markup
    return api_call("editMessageText", params)


def answer_callback(callback_id: str, text: str = "", show_alert: bool = False) -> None:
    api_call(
        "answerCallbackQuery",
        {"callback_query_id": callback_id, "text": text, "show_alert": show_alert},
    )


def inline_keyboard(rows: list[list[dict]]) -> dict:
    return {"inline_keyboard": rows}


def button(text: str, callback_data: str | None = None, url: str | None = None) -> dict:
    item = {"text": text}
    if callback_data is not None:
        item["callback_data"] = callback_data
    if url is not None:
        item["url"] = url
    return item


def money(cents: int) -> str:
    return f"{cents / 100:.2f} {CURRENCY}"


def parse_price(value: str) -> int:
    try:
        amount = Decimal(value.strip().replace(",", "."))
        if not amount.is_finite() or amount < 0:
            raise InvalidOperation
        return int((amount * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    except InvalidOperation as exc:
        raise ValueError("Цена должна быть числом от 0 и выше.") from exc


def get_setting(key: str, default: str = "") -> str:
    with db_session() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(key: str, value: str) -> None:
    with db_session() as conn:
        conn.execute(
            "INSERT INTO settings(key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )


def build_catalog() -> tuple[str, dict | None]:
    with db_session() as conn:
        products = conn.execute(
            "SELECT p.id, p.name, p.price_cents, p.description, p.stock, c.name AS category "
            "FROM products p JOIN categories c ON c.id = p.category_id ORDER BY c.id, p.id"
        ).fetchall()

    if not products:
        return "Каталог магазина\n\nТовары скоро появятся.", None

    if not BOT_USERNAME:
        raise RuntimeError("Не удалось получить имя бота для ссылок на покупку.")

    lines = ["МАГАЗИН · КАТАЛОГ", ""]
    buttons: list[list[dict]] = []
    for product in products:
        price = "по запросу" if product["price_cents"] == 0 else money(product["price_cents"])
        stock = "нет в наличии" if product["stock"] <= 0 else f"{product['stock']} шт."
        lines.append(f"{product['name']}\nРаздел: {product['category']} · Цена: {price} · Остаток: {stock}")
        if product["description"]:
            lines.append(product["description"])
        lines.append("")
        if product["stock"] > 0:
            buttons.append(
                [button(f"Купить · {product['name'][:45]}", url=f"https://t.me/{BOT_USERNAME}?start=buy_{product['id']}")]
            )

    lines.append("Нажмите «Купить» у нужного товара, чтобы подтвердить заявку в боте.")
    text = "\n".join(lines).strip()
    if len(text) > 3900:
        raise ValueError("Каталог длиннее лимита Telegram для одного поста. Сократи описания или убери часть товаров.")
    return text, inline_keyboard(buttons)


def publish_catalog() -> str:
    channel_id = get_setting("channel_id")
    if not channel_id:
        return "Сначала укажи канал командой /setchannel @имя_канала."
    text, markup = build_catalog()
    message_id = get_setting("catalog_message_id")
    if message_id:
        try:
            edit_message(channel_id, int(message_id), text, markup if markup is not None else inline_keyboard([]))
            return "Пост каталога обновлён."
        except RuntimeError as exc:
            lower = str(exc).lower()
            if "message is not modified" in lower:
                return "Пост каталога уже актуален."
            if "message to edit not found" not in lower and "message identifier is not specified" not in lower:
                raise

    posted = send_message(channel_id, text, markup)
    set_setting("catalog_message_id", str(posted["message_id"]))
    try:
        api_call("pinChatMessage", {"chat_id": channel_id, "message_id": posted["message_id"], "disable_notification": True})
    except Exception:
        pass  # Posting and editing work even if pin permissions were not granted.
    return "Пост каталога опубликован."


def refresh_catalog(chat_id: int | None) -> None:
    if not get_setting("channel_id"):
        return
    try:
        result = publish_catalog()
        if chat_id is not None:
            send_message(chat_id, result)
    except Exception as exc:
        if chat_id is not None:
            send_message(chat_id, f"Товар сохранён, но каталог в канале не обновился: {exc}")
        else:
            print(f"Could not refresh channel catalog: {exc}")


def admin_help() -> str:
    return (
        "Команды администратора:\n"
        "/setchannel @канал — привязать канал\n"
        "/publish — создать или обновить пост каталога\n"
        "/setcontact @username — контакт для покупателей\n"
        "/categories — список разделов и кодов\n"
        "/newcat Название — создать раздел\n"
        "/add КОД | Название | Цена | Остаток | Описание/ссылка\n"
        "/products — список товаров с ID\n"
        "/setprice ID Цена — изменить цену (0 = по запросу)\n"
        "/setstock ID Количество — изменить остаток\n"
        "/setinfo ID Описание/ссылка — изменить описание\n"
        "/del ID — удалить товар\n"
        "/orders — показать заявки в ожидании"
    )


def is_admin(user_id: int | None) -> bool:
    return user_id == ADMIN_ID


def product_confirmation(chat_id: int, user_id: int, product_id: int) -> None:
    with db_session() as conn:
        product = conn.execute(
            "SELECT id, name, price_cents, description, stock FROM products WHERE id = ?",
            (product_id,),
        ).fetchone()
        if not product:
            send_message(chat_id, "Этот товар больше не найден.")
            return
        if product["stock"] <= 0:
            send_message(chat_id, f"«{product['name']}» уже нет в наличии.")
            return
        token = uuid.uuid4().hex[:12]
        conn.execute(
            "INSERT INTO confirmations(token, user_id, product_id) VALUES (?, ?, ?)",
            (token, user_id, product_id),
        )
    price = "по запросу" if product["price_cents"] == 0 else f"{money(product['price_cents'])} за штуку"
    details = (
        f"Товар: {product['name']}\nЦена: {price}\nВ наличии: {product['stock']} шт.\n\n"
        "Подтвердить заявку на одну штуку? Остаток уменьшится после подтверждения."
    )
    if product["description"]:
        details = f"{details}\n\n{product['description']}"
    markup = inline_keyboard(
        [[button("Да, хочу купить", callback_data=f"yes:{token}")], [button("Отмена", callback_data=f"no:{token}")]]
    )
    send_message(chat_id, details, markup)


def contact_markup() -> dict:
    username = get_setting("admin_contact").strip().lstrip("@").replace("https://t.me/", "")
    if username:
        link = f"https://t.me/{username}"
    else:
        link = f"tg://user?id={ADMIN_ID}"
    return inline_keyboard([[button("Написать администратору", url=link)]])


def confirm_purchase(callback: dict, token: str) -> None:
    user = callback.get("from", {})
    user_id = user.get("id")
    chat_id = callback.get("message", {}).get("chat", {}).get("id")
    if user_id is None or chat_id is None:
        return

    with db_session() as conn:
        confirmation = conn.execute(
            "SELECT user_id, product_id, status FROM confirmations WHERE token = ?", (token,)
        ).fetchone()
        if not confirmation or confirmation["user_id"] != user_id or confirmation["status"] != "pending":
            result = "Эта кнопка уже использована или заявка устарела."
            order_id = None
        else:
            product = conn.execute(
                "SELECT id, name, price_cents, stock FROM products WHERE id = ?",
                (confirmation["product_id"],),
            ).fetchone()
            if not product:
                conn.execute("UPDATE confirmations SET status = 'unavailable' WHERE token = ?", (token,))
                result = "Товар уже удалён из каталога."
                order_id = None
            else:
                changed = conn.execute(
                    "UPDATE products SET stock = stock - 1 WHERE id = ? AND stock > 0",
                    (product["id"],),
                ).rowcount
                if not changed:
                    conn.execute("UPDATE confirmations SET status = 'unavailable' WHERE token = ?", (token,))
                    result = "Товар только что закончился."
                    order_id = None
                else:
                    first = user.get("first_name", "")
                    last = user.get("last_name", "")
                    full_name = f"{first} {last}".strip()
                    cur = conn.execute(
                        "INSERT INTO orders(user_id, username, product_name, quantity, unit_price_cents, "
                        "contact, product_id, full_name, status) VALUES (?, ?, ?, 1, ?, '', ?, ?, 'new')",
                        (
                            user_id,
                            user.get("username", ""),
                            product["name"],
                            product["price_cents"],
                            product["id"],
                            full_name,
                        ),
                    )
                    order_id = cur.lastrowid
                    conn.execute("UPDATE confirmations SET status = 'confirmed' WHERE token = ?", (token,))
                    result = "Заявка принята."

    if order_id is None:
        answer_callback(callback["id"], result, show_alert=True)
        try:
            edit_message(chat_id, callback["message"]["message_id"], result, inline_keyboard([]))
        except Exception:
            send_message(chat_id, result)
        return

    answer_callback(callback["id"], "Заявка отправлена.")
    try:
        edit_message(
            chat_id,
            callback["message"]["message_id"],
            f"Заявка #{order_id} отправлена администратору. Остаток зарезервирован.",
            inline_keyboard([]),
        )
    except Exception:
        pass
    refresh_catalog(None)
    try:
        send_message(
            chat_id,
            "Напиши администратору, чтобы завершить покупку.",
            contact_markup(),
        )
    except Exception:
        pass

    username = f"@{user['username']}" if user.get("username") else "не указан"
    full_name = f"{user.get('first_name', '')} {user.get('last_name', '')}".strip() or "не указано"
    price = "по запросу" if product["price_cents"] == 0 else money(product["price_cents"])
    admin_text = (
        f"Новая заявка #{order_id}\nТовар: {product['name']}\nЦена: {price}\n"
        f"Покупатель: {full_name}\nUsername: {username}\nID: {user_id}\n"
        "Остаток зарезервирован. Выбери результат:"
    )
    actions = inline_keyboard(
        [[button("Продан", callback_data=f"sold:{order_id}"), button("Вернуть в продажу", callback_data=f"return:{order_id}")]]
    )
    try:
        send_message(ADMIN_ID, admin_text, actions)
    except Exception as exc:
        print(f"Could not notify admin about order {order_id}: {exc}")


def process_admin_order(callback: dict, order_id: int, action: str) -> None:
    if not is_admin(callback.get("from", {}).get("id")):
        answer_callback(callback["id"], "Эта кнопка доступна только администратору.", show_alert=True)
        return

    with db_session() as conn:
        order = conn.execute(
            "SELECT id, user_id, product_id, product_name, status FROM orders WHERE id = ?",
            (order_id,),
        ).fetchone()
        if not order or order["status"] != "new":
            updated = False
        else:
            if action == "return":
                conn.execute("UPDATE products SET stock = stock + 1 WHERE id = ?", (order["product_id"],))
                conn.execute("UPDATE orders SET status = 'returned' WHERE id = ?", (order_id,))
            else:
                conn.execute("UPDATE orders SET status = 'sold' WHERE id = ?", (order_id,))
            updated = True

    if not updated:
        answer_callback(callback["id"], "Заявка уже обработана или не найдена.", show_alert=True)
        return

    answer_callback(callback["id"], "Готово.")
    status_text = "Продан" if action == "sold" else "Возвращён в продажу"
    message = callback.get("message", {})
    if message.get("chat") and message.get("message_id"):
        try:
            edit_message(
                message["chat"]["id"],
                message["message_id"],
                f"Заявка #{order_id} · {order['product_name']}\nСтатус: {status_text}.",
                inline_keyboard([]),
            )
        except Exception:
            pass
    if action == "return":
        refresh_catalog(ADMIN_ID)
        try:
            send_message(order["user_id"], f"Заявка #{order_id} отменена. Товар снова доступен в каталоге.")
        except Exception:
            pass


def handle_callback(callback: dict) -> None:
    data = callback.get("data", "")
    if data.startswith("yes:"):
        confirm_purchase(callback, data.partition(":")[2])
    elif data.startswith("no:"):
        token = data.partition(":")[2]
        user_id = callback.get("from", {}).get("id")
        chat = callback.get("message", {}).get("chat", {})
        with db_session() as conn:
            cur = conn.execute(
                "UPDATE confirmations SET status = 'cancelled' WHERE token = ? AND user_id = ? AND status = 'pending'",
                (token, user_id),
            )
        answer_callback(callback["id"], "Отменено." if cur.rowcount else "Заявка уже обработана.")
        if chat.get("id") and callback.get("message", {}).get("message_id"):
            try:
                edit_message(chat["id"], callback["message"]["message_id"], "Покупка отменена.", inline_keyboard([]))
            except Exception:
                pass
    elif data.startswith("sold:") or data.startswith("return:"):
        action, _, order_id = data.partition(":")
        try:
            process_admin_order(callback, int(order_id), action)
        except ValueError:
            answer_callback(callback["id"], "Некорректный номер заявки.", show_alert=True)


def admin_command(chat_id: int, text: str) -> bool:
    parts = text.strip().split(maxsplit=1)
    command = parts[0].split("@", 1)[0].lower()
    argument = parts[1].strip() if len(parts) > 1 else ""

    if command in ("/help", "/admin"):
        send_message(chat_id, admin_help())
    elif command == "/setchannel":
        if not argument:
            send_message(chat_id, "Формат: /setchannel @имя_канала или /setchannel -100…")
        else:
            old_channel = get_setting("channel_id")
            old_message_id = get_setting("catalog_message_id")
            if old_channel and old_message_id and old_channel != argument:
                try:
                    api_call("deleteMessage", {"chat_id": old_channel, "message_id": int(old_message_id)})
                except Exception:
                    pass
            set_setting("channel_id", argument)
            if old_channel != argument:
                set_setting("catalog_message_id", "")
            refresh_catalog(chat_id)
    elif command == "/publish":
        if argument.lower() == "new":
            old_channel = get_setting("channel_id")
            old_message_id = get_setting("catalog_message_id")
            if old_channel and old_message_id:
                try:
                    api_call("deleteMessage", {"chat_id": old_channel, "message_id": int(old_message_id)})
                except Exception:
                    pass
            set_setting("catalog_message_id", "")
        try:
            send_message(chat_id, publish_catalog())
        except Exception as exc:
            send_message(chat_id, f"Не удалось опубликовать каталог: {exc}")
    elif command == "/setcontact":
        contact = argument.strip()
        if contact.startswith("https://t.me/"):
            contact = contact.removeprefix("https://t.me/").strip("/")
        contact = contact.lstrip("@")
        if not contact or any(ch.isspace() for ch in contact) or "/" in contact:
            send_message(chat_id, "Формат: /setcontact @username")
        else:
            set_setting("admin_contact", contact)
            send_message(chat_id, "Контакт для покупателей сохранён.")
    elif command == "/categories":
        with db_session() as conn:
            categories = conn.execute("SELECT code, name FROM categories ORDER BY id").fetchall()
        send_message(chat_id, "Разделы:\n" + "\n".join(f"{row['code']} — {row['name']}" for row in categories))
    elif command == "/newcat":
        if not argument:
            send_message(chat_id, "Формат: /newcat Название раздела")
        else:
            code = f"custom_{uuid.uuid4().hex[:10]}"
            with db_session() as conn:
                conn.execute("INSERT INTO categories(code, name) VALUES (?, ?)", (code, argument[:80]))
            send_message(chat_id, f"Раздел создан. Код: {code}")
    elif command == "/add":
        fields = argument.split("|", 4)
        if len(fields) != 5:
            send_message(chat_id, "Формат: /add КОД | Название | Цена | Остаток | Описание/ссылка")
            return True
        category_key, name, price_text, stock_text, description = [field.strip() for field in fields]
        if not name:
            send_message(chat_id, "Укажи название товара.")
            return True
        try:
            price_cents = parse_price(price_text)
            stock = int(stock_text)
            if stock < 0:
                raise ValueError
        except (ValueError, OverflowError) as exc:
            send_message(chat_id, f"Проверь цену и остаток: {exc}")
            return True
        with db_session() as conn:
            category = conn.execute(
                "SELECT id FROM categories WHERE lower(code) = lower(?) OR lower(name) = lower(?)",
                (category_key, category_key),
            ).fetchone()
            if not category:
                send_message(chat_id, "Раздел не найден. Посмотри список через /categories.")
                return True
            cur = conn.execute(
                "INSERT INTO products(category_id, name, price_cents, description, stock) VALUES (?, ?, ?, ?, ?)",
                (category["id"], name[:120], price_cents, description[:1500], stock),
            )
            product_id = cur.lastrowid
        send_message(chat_id, f"Товар добавлен, ID {product_id}.")
        refresh_catalog(chat_id)
    elif command == "/products":
        with db_session() as conn:
            products = conn.execute(
                "SELECT p.id, p.name, p.price_cents, p.stock, c.name AS category "
                "FROM products p JOIN categories c ON c.id = p.category_id ORDER BY p.id DESC LIMIT 40"
            ).fetchall()
        if not products:
            send_message(chat_id, "Товаров пока нет.")
        else:
            lines = [
                f"#{row['id']} · {row['category']} · {row['name']} · "
                f"{'по запросу' if row['price_cents'] == 0 else money(row['price_cents'])} · остаток {row['stock']}"
                for row in products
            ]
            send_message(chat_id, "Товары:\n" + "\n".join(lines))
    elif command == "/setprice":
        args = argument.split()
        if len(args) != 2:
            send_message(chat_id, "Формат: /setprice ID Цена")
        else:
            try:
                product_id, price_cents = int(args[0]), parse_price(args[1])
            except (ValueError, OverflowError) as exc:
                send_message(chat_id, f"Проверь ID и цену: {exc}")
            else:
                with db_session() as conn:
                    cur = conn.execute("UPDATE products SET price_cents = ? WHERE id = ?", (price_cents, product_id))
                send_message(chat_id, "Цена обновлена." if cur.rowcount else "Товар не найден.")
                if cur.rowcount:
                    refresh_catalog(chat_id)
    elif command == "/setstock":
        args = argument.split()
        if len(args) != 2:
            send_message(chat_id, "Формат: /setstock ID Количество")
        else:
            try:
                product_id, stock = int(args[0]), int(args[1])
                if stock < 0:
                    raise ValueError
            except ValueError:
                send_message(chat_id, "Укажи ID и остаток — целые числа от 0.")
            else:
                with db_session() as conn:
                    cur = conn.execute("UPDATE products SET stock = ? WHERE id = ?", (stock, product_id))
                send_message(chat_id, "Остаток обновлён." if cur.rowcount else "Товар не найден.")
                if cur.rowcount:
                    refresh_catalog(chat_id)
    elif command == "/setinfo":
        args = argument.split(maxsplit=1)
        if not args:
            send_message(chat_id, "Формат: /setinfo ID Описание или ссылка")
        else:
            try:
                product_id = int(args[0])
            except ValueError:
                send_message(chat_id, "ID должен быть числом.")
            else:
                description = args[1][:1500] if len(args) == 2 else ""
                with db_session() as conn:
                    cur = conn.execute("UPDATE products SET description = ? WHERE id = ?", (description, product_id))
                send_message(chat_id, "Описание обновлено." if cur.rowcount else "Товар не найден.")
                if cur.rowcount:
                    refresh_catalog(chat_id)
    elif command == "/del":
        try:
            product_id = int(argument)
        except ValueError:
            send_message(chat_id, "Формат: /del ID")
        else:
            with db_session() as conn:
                pending = conn.execute(
                    "SELECT 1 FROM orders WHERE product_id = ? AND status = 'new' LIMIT 1", (product_id,)
                ).fetchone()
                cur = conn.execute("DELETE FROM products WHERE id = ?", (product_id,)) if not pending else None
            if pending:
                send_message(chat_id, "Сначала обработай заявки по этому товару кнопками в сообщении админа.")
            else:
                send_message(chat_id, "Товар удалён." if cur.rowcount else "Товар не найден.")
                if cur.rowcount:
                    refresh_catalog(chat_id)
    elif command == "/orders":
        with db_session() as conn:
            orders = conn.execute("SELECT * FROM orders WHERE status = 'new' ORDER BY id DESC LIMIT 10").fetchall()
        if not orders:
            send_message(chat_id, "Заявок в ожидании нет.")
        else:
            for order in orders:
                username = f"@{order['username']}" if order["username"] else "не указан"
                name = order["full_name"] or "не указано"
                price = "по запросу" if order["unit_price_cents"] == 0 else money(order["unit_price_cents"])
                text = (
                    f"Заявка #{order['id']}\nТовар: {order['product_name']}\nЦена: {price}\n"
                    f"Покупатель: {name}\nUsername: {username}\nID: {order['user_id']}"
                )
                markup = inline_keyboard(
                    [[button("Продан", callback_data=f"sold:{order['id']}"), button("Вернуть в продажу", callback_data=f"return:{order['id']}")]]
                )
                send_message(chat_id, text, markup)
    else:
        return False
    return True


def handle_message(message: dict) -> None:
    chat_id = message.get("chat", {}).get("id")
    user = message.get("from", {})
    text = (message.get("text") or "").strip()
    if chat_id is None or not text:
        return
    user_id = user.get("id")
    command = text.split(maxsplit=1)[0].split("@", 1)[0].lower() if text.startswith("/") else ""

    if command == "/start":
        args = text.split(maxsplit=1)
        payload = args[1].strip() if len(args) > 1 else ""
        if payload.startswith("buy_"):
            try:
                product_id = int(payload[4:])
            except ValueError:
                send_message(chat_id, "Ссылка на товар некорректна. Вернись в канал и нажми Купить ещё раз.")
            else:
                product_confirmation(chat_id, user_id, product_id)
        elif is_admin(user_id):
            send_message(chat_id, "Панель магазина. Команды управления: /help")
        else:
            send_message(chat_id, "Открой пост каталога в канале и нажми «Купить» у нужного товара.")
        return

    if is_admin(user_id) and command:
        if admin_command(chat_id, text):
            return
    if command == "/cancel":
        send_message(chat_id, "Сейчас нет активной заявки.")
    elif command:
        send_message(chat_id, "Открой каталог в канале и нажми «Купить» у нужного товара.")


def main() -> None:
    global BOT_USERNAME
    if not BOT_TOKEN:
        raise SystemExit("Set BOT_TOKEN environment variable first.")
    init_db()
    me = api_call("getMe")
    BOT_USERNAME = me.get("username", "")
    api_call("deleteWebhook", {"drop_pending_updates": False})
    print(f"Shop bot @{BOT_USERNAME} is running. Admin ID: {ADMIN_ID}")
    offset = None
    while True:
        try:
            params: dict = {"timeout": 30, "allowed_updates": ["message", "callback_query"]}
            if offset is not None:
                params["offset"] = offset
            updates = api_call("getUpdates", params, timeout=40)
            for update in updates:
                offset = update["update_id"] + 1
                try:
                    if "message" in update:
                        handle_message(update["message"])
                    elif "callback_query" in update:
                        handle_callback(update["callback_query"])
                except Exception:
                    traceback.print_exc()
        except KeyboardInterrupt:
            print("Stopping shop bot.")
            return
        except Exception:
            traceback.print_exc()
            time.sleep(3)


if __name__ == "__main__":
    main()
