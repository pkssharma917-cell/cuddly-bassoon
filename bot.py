import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes
)
from config import (
    TELEGRAM_TOKEN, OWNER_ID, OWNER_USERNAME,
    REFERRAL_BONUS, REFERRAL_JOIN_BONUS
)
from account_manager import AccountManager
from bomber import Bomber
import credits as credit_store
import giftcodes
import referral
import history
import settings
import users
import fonts

am = AccountManager()
bomber = Bomber(am)
user_state = {}


def is_owner(uid):
    return uid == OWNER_ID


def F(t):
    return fonts.apply_font(t, settings.get("font_style") or "normal")


def account_status():
    accs = am.list_accounts()
    active = sum(1 for a in accs if a["logged_in"])
    inactive = len(accs) - active
    return f"✅ Active: {active}  ❌ Band: {inactive}  📱 Total: {len(accs)}"


def main_keyboard(uid):
    s = settings.get_all()
    kb = [
        [InlineKeyboardButton(F(s["btn_add_wa"]), callback_data="add_wa")],
        [InlineKeyboardButton(F(s["btn_bomber"]), callback_data="bomber")],
        [InlineKeyboardButton(F(s["btn_accounts"]), callback_data="list_acc")],
        [InlineKeyboardButton(F(s["btn_credits"]), callback_data="my_credits")],
        [InlineKeyboardButton(F(s["btn_gift"]), callback_data="claim_gift")],
        [InlineKeyboardButton(F(s["btn_referral"]), callback_data="referral")],
        [InlineKeyboardButton(F(s["btn_history"]), callback_data="history")],
        [InlineKeyboardButton(F(s["btn_buy"]), callback_data="buy_credits")],
        [InlineKeyboardButton(F(s["btn_transfer"]), callback_data="transfer_credits")],
        [InlineKeyboardButton(F(s["btn_support"]), callback_data="support"),
         InlineKeyboardButton(F(s["btn_info"]), callback_data="info")],
    ]
    if is_owner(uid):
        kb.append([InlineKeyboardButton(F(s["btn_admin"]), callback_data="admin_panel")])
    return InlineKeyboardMarkup(kb)


def admin_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🎁 Create Gift", callback_data="admin_gift")],
        [InlineKeyboardButton("📋 List Gifts", callback_data="admin_list_gift")],
        [InlineKeyboardButton("💰 Add Credits", callback_data="admin_add_credits")],
        [InlineKeyboardButton("📢 Broadcast", callback_data="admin_broadcast")],
        [InlineKeyboardButton("🖼 Set QR", callback_data="admin_set_qr")],
        [InlineKeyboardButton("🏷 Set UPI", callback_data="admin_set_upi")],
        [InlineKeyboardButton("💲 Set Price", callback_data="admin_set_price")],
        [InlineKeyboardButton("✏️ Rename", callback_data="admin_rename")],
        [InlineKeyboardButton("📝 Texts", callback_data="admin_set_texts")],
        [InlineKeyboardButton("🔤 Font", callback_data="admin_font")],
        [InlineKeyboardButton("📊 Stats", callback_data="admin_stats")],
        [InlineKeyboardButton("⬅️ Back", callback_data="back_main")],
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    users.add_user(uid)
    if context.args and context.args[0].startswith("ref_"):
        try:
            rid = int(context.args[0].replace("ref_", ""))
            ok, msg = referral.register(uid, rid)
            if ok:
                history.add(uid, "referral", f"by {rid}")
                await update.message.reply_text(F(f"🤝 {msg}"))
        except Exception:
            pass
    bal = credit_store.get_credits(uid)
    s = settings.get_all()
    txt = (f"👋 {s['bot_name']} me swagat!\n\n"
           f"📊 WP Accounts:\n{account_status()}\n\n"
           f"👤 Owner: {OWNER_USERNAME}\n"
           f"💰 Credits: {bal}\n\n"
           f"Neeche button choose karein:")
    await update.message.reply_text(F(txt), reply_markup=main_keyboard(uid))


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    uid = q.from_user.id
    users.add_user(uid)
    await q.answer()
    d = q.data
    s = settings.get_all()

    if d == "add_wa":
        user_state[uid] = {"step": "await_account_name"}
        await q.edit_message_text(F("Account name bhejein (e.g. acc1):"))

    elif d == "bomber":
        if credit_store.get_credits(uid) <= 0:
            await q.edit_message_text(F("❌ Credits nahi."), reply_markup=main_keyboard(uid))
            return
        user_state[uid] = {"step": "await_phone"}
        await q.edit_message_text(F("📞 Target number (+91...):"))

    elif d == "list_acc":
        accs = am.list_accounts()
        text = "\n".join(f"{a['id']} - {'✅' if a['logged_in'] else '❌'}" for a in accs) or "Koi account nahi"
        await q.edit_message_text(F(text), reply_markup=main_keyboard(uid))

    elif d == "my_credits":
        await q.edit_message_text(F(f"💰 Balance: {credit_store.get_credits(uid)}"), reply_markup=main_keyboard(uid))

    elif d == "claim_gift":
        user_state[uid] = {"step": "await_gift_code"}
        await q.edit_message_text(F("Gift code bhejein:"))

    elif d == "referral":
        me = await context.bot.get_me()
        link = referral.get_link(me.username, uid)
        cnt = referral.stats(uid)
        await q.edit_message_text(
            F(f"🤝 Link:\n{link}\n\n👥 Total: {cnt}\n🎁 Bonus: {REFERRAL_BONUS}"),
            reply_markup=main_keyboard(uid))

    elif d == "history":
        items = history.get_user(uid, 15)
        text = "\n".join(f"{i['action']}: {i['detail']}" for i in items) or "Koi history nahi"
        await q.edit_message_text(F(text), reply_markup=main_keyboard(uid))

    elif d == "buy_credits":
        await q.edit_message_text(
            F(f"🛒 Buy Credits\n\n💳 UPI: {s['upi_id']}\n💲 {s['price_per_credit']}\n"
              f"🖼 QR: {s['upi_qr_url'] or '(not set)'}\n\nContact: {OWNER_USERNAME}"),
            reply_markup=main_keyboard(uid))

    elif d == "transfer_credits":
        user_state[uid] = {"step": "await_transfer_target"}
        await q.edit_message_text(F("Kis user ID ko?"))

    elif d == "support":
        user_state[uid] = {"step": "await_support_msg"}
        await q.edit_message_text(F(f"{s['support_text']}\n\nApna message likhein:"))

    elif d == "info":
        await q.edit_message_text(
            F(f"ℹ️ {s['bot_name']}\n\n{s['bot_details']}\n\n"
              f"📊 WP: {account_status()}\n\n📞 Contact: {OWNER_USERNAME}"),
            reply_markup=main_keyboard(uid))

    elif d == "admin_panel":
        if not is_owner(uid): return
        await q.edit_message_text(F("⚙️ Admin Panel"), reply_markup=admin_keyboard())

    elif d == "back_main":
        await q.edit_message_text(F("Panel"), reply_markup=main_keyboard(uid))

    elif d == "admin_gift":
        if not is_owner(uid): return
        user_state[uid] = {"step": "admin_gift_credits"}
        await q.edit_message_text(F("Gift me kitne credits?"))

    elif d == "admin_list_gift":
        if not is_owner(uid): return
        codes = giftcodes.list_codes()
        text = "\n".join(f"{c}: {v['credits']}cr ({len(v['used_by'])}/{v['max_uses']})"
                         for c, v in codes.items()) or "Koi code nahi"
        await q.edit_message_text(F(text), reply_markup=admin_keyboard())

    elif d == "admin_add_credits":
        if not is_owner(uid): return
        user_state[uid] = {"step": "admin_add_credits_input"}
        await q.edit_message_text(F("Format: user_id amount"))

    elif d == "admin_broadcast":
        if not is_owner(uid): return
        user_state[uid] = {"step": "admin_broadcast_input"}
        await q.edit_message_text(F("Broadcast message likhein:"))

    elif d == "admin_set_qr":
        if not is_owner(uid): return
        user_state[uid] = {"step": "admin_set_qr_url"}
        await q.edit_message_text(F("QR image URL:"))

    elif d == "admin_set_upi":
        if not is_owner(uid): return
        user_state[uid] = {"step": "admin_set_upi_id"}
        await q.edit_message_text(F("UPI ID:"))

    elif d == "admin_set_price":
        if not is_owner(uid): return
        user_state[uid] = {"step": "admin_set_price_val"}
        await q.edit_message_text(F("Price text (e.g. 1 credit = ₹1):"))

    elif d == "admin_rename":
        if not is_owner(uid): return
        keys = [("btn_add_wa","Add WhatsApp"),("btn_bomber","Send Bomber"),
                ("btn_accounts","Accounts"),("btn_credits","My Credits"),
                ("btn_gift","Claim Gift"),("btn_referral","Referral"),
                ("btn_history","History"),("btn_buy","Buy Credits"),
                ("btn_transfer","Transfer Credits"),("btn_support","Support"),
                ("btn_info","Info"),("btn_admin","Admin Panel")]
        text = "Format: key|new name\n\n" + "\n".join(f"{k} = {v}" for k, v in keys)
        user_state[uid] = {"step": "admin_rename_input"}
        await q.edit_message_text(F(text))

    elif d == "admin_set_texts":
        if not is_owner(uid): return
        keys = [("bot_name","Bot name"),("bot_details","Bot details"),
                ("support_text","Support text")]
        text = "Format: key|text\n\n" + "\n".join(f"{k} = {v}" for k, v in keys)
        user_state[uid] = {"step": "admin_set_texts_input"}
        await q.edit_message_text(F(text))

    elif d == "admin_font":
        if not is_owner(uid): return
        kb = []
        for key, name, sample in fonts.font_list():
            kb.append([InlineKeyboardButton(f"{sample}  —  {name}", callback_data=f"set_font_{key}")])
        kb.append([InlineKeyboardButton("⬅️ Back", callback_data="admin_panel")])
        await q.edit_message_text(F("🔤 Font select karein:"), reply_markup=InlineKeyboardMarkup(kb))

    elif d.startswith("set_font_"):
        if not is_owner(uid): return
        style = d.replace("set_font_", "")
        settings.set_value("font_style", style)
        await q.edit_message_text(
            F(f"✅ Font: {fonts.FONTS[style]['name']}\nSample: {fonts.font_sample(style)}"),
            reply_markup=admin_keyboard())

    elif d == "admin_stats":
        if not is_owner(uid): return
        u = users.all_users()
        c = credit_store._load() if hasattr(credit_store, "_load") else {}
        total = sum(c.values()) if c else 0
        await q.edit_message_text(
            F(f"📊 Users: {len(u)}\n💰 Credits: {total}\n{account_status()}"),
            reply_markup=admin_keyboard())


async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text.strip()
    state = user_state.get(uid, {})
    step = state.get("step")
    if not step:
        await update.message.reply_text(F("Button choose karein."), reply_markup=main_keyboard(uid))
        return

    # ---------- Add WhatsApp: account name ----------
    if step == "await_account_name":
        aid = text.replace(" ", "_")
        state["data"] = {"aid": aid}
        state["step"] = "await_wa_phone"
        user_state[uid] = state
        await update.message.reply_text(
            F("Ab WhatsApp number bhejein (country code ke saath, e.g. +919876543210):")
        )
        return

    # ---------- Add WhatsApp: phone number -> generate code ----------
    if step == "await_wa_phone":
        phone = text.strip()
        if not phone.startswith("+"):
            await update.message.reply_text(F("Number + se shuru ho (e.g. +91...)"))
            return
        aid = state["data"]["aid"]
        state["data"]["phone"] = phone
        state["step"] = "await_pairing_code"
        user_state[uid] = state

        await update.message.reply_text(F("Chrome khul raha hai, code generate ho raha hai..."))

        loop = asyncio.get_event_loop()
        ok, result = await loop.run_in_executor(None, am.generate_code, aid, phone)

        if not ok:
            user_state.pop(uid, None)
            await update.message.reply_text(F(f"❌ Fail: {result}"), reply_markup=main_keyboard(uid))
            return

        state["data"]["expected_code"] = result
        user_state[uid] = state

        await update.message.reply_text(
            F(f"🔑 Pairing code: {result}\n\n"
              f"Ab phone par WhatsApp kholein → Settings → Linked Devices → "
              f"Link with phone number → ye code enter karein.\n\n"
              f"Code enter karne ke baad yahan 'DONE' likhein.")
        )
        return

    # ---------- Add WhatsApp: user enters DONE ----------
    if step == "await_pairing_code":
        if text.strip().upper() != "DONE":
            await update.message.reply_text(F("Code phone par enter karo, phir 'DONE' likho."))
            return
        aid = state["data"]["aid"]
        user_state.pop(uid, None)

        await update.message.reply_text(F("Login check ho raha hai..."))
        loop = asyncio.get_event_loop()
        ok, msg = await loop.run_in_executor(None, am.wait_login, aid, 180)

        if ok:
            await update.message.reply_text(
                F(f"✅ Account '{aid}' login ho gaya!"),
                reply_markup=main_keyboard(uid)
            )
        else:
            await update.message.reply_text(
                F(f"❌ Login fail: {msg}"),
                reply_markup=main_keyboard(uid)
            )
        return

    # ---------- Bomber: phone ----------
    if step == "await_phone":
        if not text.startswith("+"):
            await update.message.reply_text(F("Number + se shuru ho"))
            return
        state["data"] = {"phone": text}
        state["step"] = "await_message"
        user_state[uid] = state
        await update.message.reply_text(F("💬 Message likhein:"))
        return

    # ---------- Bomber: message ----------
    if step == "await_message":
        state["data"]["message"] = text
        state["step"] = "await_count"
        user_state[uid] = state
        await update.message.reply_text(F(f"🔢 Kitne messages?\n💰 Credits: {credit_store.get_credits(uid)}"))
        return

    # ---------- Bomber: count -> start ----------
    if step == "await_count":
        try:
            count = int(text)
            if count <= 0: raise ValueError
        except ValueError:
            await update.message.reply_text(F("Positive number."))
            return
        phone = state["data"]["phone"]
        msg = state["data"]["message"]
        user_state.pop(uid, None)
        bal = credit_store.get_credits(uid)
        if bal < count:
            await update.message.reply_text(F(f"❌ Credits kam: {bal} < {count}"), reply_markup=main_keyboard(uid))
            return
        accounts = am.get_logged_in()
        if not accounts:
            await update.message.reply_text(F("❌ Koi account logged in nahi"), reply_markup=main_keyboard(uid))
            return
        ok, m = bomber.start(uid, phone, msg, count)
        if not ok:
            await update.message.reply_text(F(f"❌ {m}"), reply_markup=main_keyboard(uid))
            return
        status_msg = await update.message.reply_text(F(f"💣 Started: {phone} | {count} | {len(accounts)} acc"))

        async def prog():
            while bomber.running:
                await asyncio.sleep(3)
                st = bomber.status()
                try:
                    await status_msg.edit_text(F(
                        f"💣 Chal raha...\n✅ {st['sent']}/{st['target']}\n❌ {st['failed']}\n"
                        f"💰 {credit_store.get_credits(uid)}"))
                except Exception:
                    pass
            st = bomber.status()
            try:
                await status_msg.edit_text(F(
                    f"✅ Done!\n✅ {st['sent']}/{st['target']}\n❌ {st['failed']}\n"
                    f"💰 {credit_store.get_credits(uid)}"))
            except Exception:
                pass
            await update.message.reply_text(F("Panel"), reply_markup=main_keyboard(uid))

        asyncio.create_task(prog())
        return

    # ---------- Gift code ----------
    if step == "await_gift_code":
        user_state.pop(uid, None)
        ok, result = giftcodes.claim_code(uid, text)
        if not ok:
            await update.message.reply_text(F(f"❌ {result}"), reply_markup=main_keyboard(uid))
            return
        credit_store.add_credits(uid, result)
        history.add(uid, "gift", f"+{result}")
        await update.message.reply_text(F(f"✅ {result} credits!"), reply_markup=main_keyboard(uid))
        return

    # ---------- Transfer ----------
    if step == "await_transfer_target":
        try:
            t = int(text)
        except ValueError:
            await update.message.reply_text(F("Valid user ID"))
            return
        state["data"] = {"target": t}
        state["step"] = "await_transfer_amount"
        user_state[uid] = state
        await update.message.reply_text(F("Amount?"))
        return

    if step == "await_transfer_amount":
        try:
            amt = int(text)
        except ValueError:
            await update.message.reply_text(F("Number"))
            return
        t = state["data"]["target"]
        user_state.pop(uid, None)
        ok, m = credit_store.transfer_credits(uid, t, amt)
        history.add(uid, "transfer", f"to {t}: {amt}")
        await update.message.reply_text(F(f"{'✅' if ok else '❌'} {m}"), reply_markup=main_keyboard(uid))
        return

    # ---------- Support ----------
    if step == "await_support_msg":
        user_state.pop(uid, None)
        try:
            await context.bot.send_message(
                chat_id=OWNER_ID,
                text=f"🆘 Support\n\nFrom: {uid}\nUsername: @{update.effective_user.username or 'none'}\n\n{text}")
            await update.message.reply_text(F("✅ Owner ko bhej diya"), reply_markup=main_keyboard(uid))
        except Exception as e:
            await update.message.reply_text(F(f"❌ {e}"), reply_markup=main_keyboard(uid))
        return

    # ---------- Admin: gift ----------
    if step == "admin_gift_credits" and is_owner(uid):
        try:
            c = int(text)
        except ValueError:
            await update.message.reply_text(F("Number"))
            return
        code = giftcodes.generate_code(c)
        user_state.pop(uid, None)
        await update.message.reply_text(F(f"🎁 {code} ({c}cr)"), reply_markup=admin_keyboard())
        return

    # ---------- Admin: add credits ----------
    if step == "admin_add_credits_input" and is_owner(uid):
        try:
            p = text.split()
            t, a = int(p[0]), int(p[1])
        except Exception:
            await update.message.reply_text(F("Format: user_id amount"))
            return
        nb = credit_store.add_credits(t, a)
        user_state.pop(uid, None)
        await update.message.reply_text(F(f"✅ {t} +{a}. New: {nb}"), reply_markup=admin_keyboard())
        return

    # ---------- Admin: broadcast ----------
    if step == "admin_broadcast_input" and is_owner(uid):
        user_state.pop(uid, None)
        u = users.all_users()
        sent = failed = 0
        for x in u:
            try:
                await context.bot.send_message(chat_id=x, text=F(f"📢 {text}"))
                sent += 1
            except Exception:
                failed += 1
        await update.message.reply_text(F(f"📢 Done. ✅ {sent} ❌ {failed}"), reply_markup=admin_keyboard())
        return

    # ---------- Admin: set QR ----------
    if step == "admin_set_qr_url" and is_owner(uid):
        settings.set_value("upi_qr_url", text)
        user_state.pop(uid, None)
        await update.message.reply_text(F("✅ QR set"), reply_markup=admin_keyboard())
        return

    # ---------- Admin: set UPI ----------
    if step == "admin_set_upi_id" and is_owner(uid):
        settings.set_value("upi_id", text)
        user_state.pop(uid, None)
        await update.message.reply_text(F("✅ UPI set"), reply_markup=admin_keyboard())
        return

    # ---------- Admin: set price ----------
    if step == "admin_set_price_val" and is_owner(uid):
        settings.set_value("price_per_credit", text)
        user_state.pop(uid, None)
        await update.message.reply_text(F("✅ Price set"), reply_markup=admin_keyboard())
        return

    # ---------- Admin: rename ----------
    if step == "admin_rename_input" and is_owner(uid):
        if "|" not in text:
            await update.message.reply_text(F("Format: key|name"))
            return
        k, v = text.split("|", 1)
        settings.set_value(k.strip(), v.strip())
        user_state.pop(uid, None)
        await update.message.reply_text(F("✅ Renamed"), reply_markup=admin_keyboard())
        return

    # ---------- Admin: set texts ----------
    if step == "admin_set_texts_input" and is_owner(uid):
        if "|" not in text:
            await update.message.reply_text(F("Format: key|text"))
            return
        k, v = text.split("|", 1)
        settings.set_value(k.strip(), v.strip())
        user_state.pop(uid, None)
        await update.message.reply_text(F("✅ Set"), reply_markup=admin_keyboard())
        return

    await update.message.reply_text(F("Samajh nahi aaya"), reply_markup=main_keyboard(uid))


def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))
    print("[BOT] chal raha hai...")
    app.run_polling()


if __name__ == "__main__":
    main()
