<p align="center">
  <a id="top"></a>
  <picture>
    <source media="(max-width: 576px) and (prefers-color-scheme: light)" srcset="docs/readme/compact-light.svg">
    <source media="(max-width: 576px)" srcset="docs/readme/compact.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/readme/cover-light.svg">
    <img src="docs/readme/cover.svg" alt="Channel Shop — Магазин в одном посте" width="100%">
  </picture>
</p>

<p align="center">
  <a href="#start"><img src="docs/readme/start-mint.svg" alt="Запуск" width="112"></a> &nbsp;
  <a href="https://github.com/rnsnwk-afk/channel-shop-bot/archive/refs/heads/main.zip"><img src="docs/readme/zip.svg" alt="Скачать ZIP" width="147"></a> &nbsp;
  <a href="https://rnsnwk-afk.github.io/channel-shop-bot/"><img src="docs/showcase/site.svg" alt="Обзор" width="115"></a>
</p>

<p align="center"><strong>Магазин в одном посте канала: каталог, остатки и кнопки «Купить»</strong></p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white" alt="SQLite">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-View_and_Reference-lightgrey" alt="View and Reference License"></a>
</p>

<p align="center">
  <a href="#stats">Статистика</a> · <a href="https://github.com/rnsnwk-afk/channel-shop-bot/discussions">Обсуждения</a> · <a href="https://github.com/rnsnwk-afk/channel-shop-bot/releases">Релизы</a>
</p>

<p align="center">
  <a href="https://rnsnwk-afk.github.io/channel-shop-bot/#flow"><picture><source media="(prefers-color-scheme: light)" srcset="docs/showcase/demo-light.svg"><img src="docs/showcase/demo.svg" alt="Витрина → Покупка → Остатки" width="100%"></picture></a>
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

<p align="center">
  <img src="docs/showcase/line.svg" alt="" width="100%">
</p>

<a id="stats"></a>

<details>
<summary><strong>Статистика проекта · языки, коммиты и календарь</strong></summary>

<p align="center">
  <a href="https://github.com/rnsnwk-afk/channel-shop-bot/stargazers"><img src="https://img.shields.io/github/stars/rnsnwk-afk/channel-shop-bot?style=flat&amp;label=%D0%B7%D0%B2%D1%91%D0%B7%D0%B4%D1%8B&amp;labelColor=202E3D&amp;color=62edbc" alt="Звёзды GitHub"></a>
  <a href="https://github.com/rnsnwk-afk/channel-shop-bot/forks"><img src="https://img.shields.io/github/forks/rnsnwk-afk/channel-shop-bot?style=flat&amp;label=%D1%84%D0%BE%D1%80%D0%BA%D0%B8&amp;labelColor=202E3D&amp;color=62edbc" alt="Форки GitHub"></a>
  <a href="https://github.com/rnsnwk-afk/channel-shop-bot/commits/main/"><img src="https://img.shields.io/github/last-commit/rnsnwk-afk/channel-shop-bot/main?style=flat&amp;label=%D0%BA%D0%BE%D0%BC%D0%BC%D0%B8%D1%82&amp;labelColor=202E3D&amp;color=62edbc" alt="Последнее изменение в main"></a>
  <a href="https://github.com/rnsnwk-afk/channel-shop-bot/tree/main"><img src="https://img.shields.io/github/repo-size/rnsnwk-afk/channel-shop-bot?style=flat&amp;label=%D1%80%D0%B0%D0%B7%D0%BC%D0%B5%D1%80&amp;labelColor=202E3D&amp;color=62edbc" alt="Размер репозитория"></a>
  <a href="https://github.com/rnsnwk-afk/channel-shop-bot/releases"><img src="https://img.shields.io/github/downloads/rnsnwk-afk/channel-shop-bot/total?style=flat&amp;label=%D0%B7%D0%B0%D0%B3%D1%80%D1%83%D0%B7%D0%BA%D0%B8&amp;labelColor=202E3D&amp;color=62edbc" alt="Загрузки вложений релизов"></a>
  <a href="https://github.com/rnsnwk-afk/channel-shop-bot/actions"><img src="https://github.com/rnsnwk-afk/channel-shop-bot/actions/workflows/pages/pages-build-deployment/badge.svg" alt="Публикация сайта"></a>
</p>

<p align="center">
  <a href="https://rnsnwk-afk.github.io/channel-shop-bot/#stats"><picture><source media="(prefers-color-scheme: light)" srcset="docs/showcase/chart-light.svg"><img src="docs/showcase/chart.svg" alt="6 коммитов в main. Языки проекта — Python" width="100%"></picture></a>
</p>

<p align="center">
  <a href="https://rnsnwk-afk.github.io/channel-shop-bot/#stats"><picture><source media="(prefers-color-scheme: light)" srcset="docs/showcase/grid-light.svg"><img src="docs/showcase/grid.svg" alt="Календарь активности. Активных дней — 2, рекорд подряд — 1" width="100%"></picture></a>
</p>

<p align="center">
  <a href="https://rnsnwk-afk.github.io/channel-shop-bot/#stats"><picture><source media="(prefers-color-scheme: light)" srcset="docs/showcase/events-light.svg"><img src="docs/showcase/events.svg" alt="Коммиты за последние 30 дней — 6" width="100%"></picture></a>
</p>

<p align="center">
  <a href="https://github.com/rnsnwk-afk/channel-shop-bot/tree/main"><picture><source media="(prefers-color-scheme: light)" srcset="docs/showcase/terminal-light.svg"><img src="docs/showcase/terminal.svg" alt="Клонировать channel-shop-bot через Git" width="100%"></picture></a>
</p>

Данные на 19 декабря 2026 г. Учтены коммиты в [основной ветке](https://github.com/rnsnwk-afk/channel-shop-bot/commits/main/). Доли языков рассчитаны по объёму кода в GitHub Linguist.

<p align="center">
  <a href="https://rnsnwk-afk.github.io/channel-shop-bot/#stats">Статистика на сайте</a> · <a href="https://github.com/rnsnwk-afk/channel-shop-bot/activity">Активность</a> · <a href="https://github.com/rnsnwk-afk/channel-shop-bot/actions">Сборки</a> · <a href="https://github.com/rnsnwk-afk/channel-shop-bot/releases">Релизы</a>
</p>

</details>

<p align="center">
  <a href="https://rnsnwk-afk.github.io/rnsnwk-afk/"><picture><source media="(prefers-color-scheme: light)" srcset="docs/showcase/chase-light.svg"><img src="docs/showcase/chase.svg" alt="Все проекты severom" width="100%"></picture></a>
</p>

<p align="center">
  <a href="https://github.com/rnsnwk-afk/channel-shop-bot/discussions"><img src="docs/showcase/discuss.svg" alt="Обсудить" width="133"></a> &nbsp; <a href="https://github.com/rnsnwk-afk/channel-shop-bot/releases/tag/showcase-2026.12"><img src="docs/showcase/assets.svg" alt="Оформление" width="161"></a>
</p>

<p align="center">
  <a href="https://rnsnwk-afk.github.io/rnsnwk-afk/">Портфолио</a> · <a href="https://github.com/rnsnwk-afk/channel-shop-bot/releases">Релизы</a> · <a href="LICENSE">Лицензия</a> · <a href="docs/showcase/README.md">Об оформлении</a>
</p>

<p align="center">
  <a href="#top"><picture><source media="(prefers-color-scheme: light)" srcset="docs/showcase/footer-light.svg"><img src="docs/showcase/footer.svg" alt="Наверх" width="100%"></picture></a>
</p>
