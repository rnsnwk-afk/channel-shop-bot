<p align="center">
  <picture>
    <source media="(max-width: 576px)" srcset="docs/readme/compact.svg">
    <img src="docs/readme/cover.svg" width="100%" alt="Channel Shop — Магазин в одном посте">
  </picture>
</p>

<p align="center">
  <a href="#start"><img src="docs/readme/start-mint.svg" alt="Запуск" width="112"></a> &nbsp;
  <a href="https://github.com/rnsnwk-afk/channel-shop-bot/archive/refs/heads/main.zip"><img src="docs/readme/zip.svg" alt="Скачать ZIP" width="147"></a>
</p>

<p align="center"><strong>Магазин в одном посте канала: каталог, остатки и кнопки «Купить»</strong></p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white" alt="SQLite">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-View_and_Reference-lightgrey" alt="View and Reference License"></a>
</p>

## <a><img src="docs/readme/shop.svg" width="35" alt="" align="absmiddle"></a>О проекте

The bot keeps one catalog post in a Telegram channel. It lists products, prices, links/descriptions, and remaining stock. Each in-stock product gets a **Buy** button that opens the bot and asks the customer to confirm.

After confirmation, the bot reserves one unit, updates the channel post, and sends the admin an order log with the buyer's name, username, and ID. The admin can mark it **Sold** or **Return to sale**. Returning it adds the reserved unit back to stock and updates the catalog. Payment and delivery are handled manually.

The bot uses Python 3.10+, the standard library, and SQLite.

<a id="start"></a>

## <a><img src="docs/readme/terminal.svg" width="35" alt="" align="absmiddle"></a>Run

1. Create a bot with [@BotFather](https://t.me/BotFather) and copy its token.
2. Set the token and start the bot:

   ```bash
   export BOT_TOKEN='paste-your-token-here'
   export ADMIN_ID='83312484'
   python3 bot.py
   ```

   Optional settings: `CURRENCY` (defaults to `₽`) and `SHOP_DB` (defaults to `shop.sqlite3`). Keep the token private.

3. Open the bot as admin ID `83312484` and send `/start` once. This lets the bot message you about orders.
4. Make the bot an administrator of the sales channel with permission to post, edit, delete, and pin messages.
5. In the bot, send `/setchannel @channelname` (or the channel's `-100…` ID), then `/setcontact @yourusername`.

The first `/setchannel` publishes and pins the catalog post. Later product and stock changes edit that same post. The SQLite database stores its message ID, so keep `shop.sqlite3` between restarts.

If you used the earlier bot version, existing products start with stock `0`; set their quantities with `/setstock ID Количество` before publishing.

## <a><img src="docs/readme/chat.svg" width="35" alt="" align="absmiddle"></a>Admin commands

- `/help` — show command list
- `/setchannel @channelname` — connect the sales channel
- `/publish` — create or refresh the catalog post
- `/setcontact @username` — set the link shown to buyers after they confirm
- `/categories` — list section codes
- `/newcat Название` — add a section
- `/add accounts | Telegram аккаунт | 100 | 2 | https://example.com/item` — add a product with price, stock, and description/link
- `/products` — list products and IDs
- `/setprice 1 150` — change product 1's price
- `/setstock 1 4` — set its remaining stock
- `/setinfo 1 New description or link` — change its description
- `/del 1` — delete a product (only when it has no pending order)
- `/orders` — show pending requests with the Sold/Return buttons

Use `0` as the price for “price on request.” A purchase reserves one unit; the admin's **Return to sale** button restores it. Product names accept ordinary emoji. Default section codes: `accounts`, `channels`, `stars_buy`, `stars_sell`, and `ads`.

---

<p align="center">
  <a href="https://t.me/cunemu"><img src="docs/readme/dm-mint.svg" alt="Написать в Telegram" width="222"></a>
</p>

[Портфолио severom](https://github.com/rnsnwk-afk) · [Лицензия](LICENSE)
