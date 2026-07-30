"""HTML-шаблоны писем Show2Go — карточная вёрстка в фирменном стиле.

Почтовые клиенты не умеют современный CSS → всё таблицами и инлайн-стилями.
Каждый шаблон возвращает (subject, text, html): plain-текст уходит вторым куском
multipart/alternative — фолбэк для клиентов без HTML и плюс к доставляемости.

Без внешних картинок: клиенты режут их до клика «показать» — типографика надёжнее.
"""

_BG = "#f5f2fb"      # светло-фиолетовый фон страницы (в тон светлой теме)
_INK = "#0f1419"     # основной текст
_MUTED = "#6b6580"   # вторичный текст
_ACCENT = "#aa3bff"  # фирменный фиолетовый
_ROSE = "#f43f5e"    # негативные письма (отказ/предупреждение)
_FONT = "-apple-system, 'Segoe UI', Roboto, Arial, sans-serif"


def _layout(*cards: str) -> str:
    """Общий каркас: светлый фон, колонка карточек 520px, подпись-футер."""
    body = "".join(f'<div style="margin:0 8px 12px">{card}</div>' for card in cards)
    return f"""\
<!doctype html>
<html lang="ru">
<body style="margin:0;padding:0;background-color:{_BG};word-spacing:normal">
  <div style="background-color:{_BG};padding:24px 0 8px">
    {body}
    <div style="margin:0 8px">
      <table align="center" role="presentation" cellpadding="0" cellspacing="0" border="0"
             style="width:100%;max-width:520px;margin:0 auto">
        <tr><td style="padding:16px 8px;text-align:center;
                       font-family:{_FONT};font-size:13px;line-height:20px;color:{_MUTED}">
          Это автоматическое письмо — отвечать на него не нужно.<br>
          Show2Go — билеты на события.
        </td></tr>
      </table>
    </div>
  </div>
</body>
</html>"""


def _card(inner: str, *, top_border: str | None = None) -> str:
    """Белая карточка со скруглениями; опционально цветной кант сверху.

    Кант — border-top самой таблицы, НЕ отдельная строка: свою строку с радиусами
    Gmail рисует со щелью («крыша» над карточкой).
    """
    accent = f"border-top:6px solid {top_border};" if top_border else ""
    return f"""\
<table align="center" role="presentation" cellpadding="0" cellspacing="0" border="0"
       style="width:100%;max-width:520px;margin:0 auto;background:#ffffff;
              border-radius:24px;{accent}border-collapse:separate">
  <tr><td style="padding:32px">{inner}</td></tr>
</table>"""


def _logo() -> str:
    """Текстовый логотип (внешние картинки почта режет до клика)."""
    return (
        f'<div style="font-family:{_FONT};font-size:22px;font-weight:800;'
        f'letter-spacing:-0.02em;color:{_INK};margin:0 0 24px">'
        f'Show<span style="color:{_ACCENT}">2Go</span></div>'
    )


def _h1(text: str) -> str:
    return (
        f'<h1 style="font-family:{_FONT};font-size:26px;line-height:32px;'
        f'margin:0 0 14px;font-weight:700;color:{_INK}">{text}</h1>'
    )


def _p(text: str, *, muted: bool = False) -> str:
    color = _MUTED if muted else _INK
    return (
        f'<p style="font-family:{_FONT};font-size:16px;line-height:24px;'
        f'margin:0 0 12px;color:{color}">{text}</p>'
    )


def _button(href: str, label: str) -> str:
    """Кнопка-таблица (единственный способ, который переживает Outlook)."""
    return f"""\
<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:20px 0 8px">
  <tr><td align="center" bgcolor="{_ACCENT}" style="border-radius:999px">
    <a href="{href}" target="_blank"
       style="display:inline-block;padding:15px 44px;font-family:{_FONT};font-size:15px;
              font-weight:600;color:#ffffff;text-decoration:none;border-radius:999px">
      {label}
    </a>
  </td></tr>
</table>"""


def _code_box(code: str) -> str:
    """Крупный код подтверждения в подсвеченной плашке."""
    return f"""\
<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:20px 0 8px">
  <tr><td align="center" style="background:rgba(170,59,255,0.08);border:1.5px solid rgba(170,59,255,0.35);
        border-radius:16px;padding:18px 40px;font-family:'SF Mono',Menlo,Consolas,monospace;
        font-size:32px;font-weight:700;letter-spacing:0.35em;color:{_INK}">{code}</td></tr>
</table>"""


def verification_email(code: str) -> tuple[str, str, str]:
    """Код подтверждения регистрации."""
    subject = "Код подтверждения — Show2Go"
    text = (
        f"Ваш код подтверждения: {code}\n\n"
        "Введите его на странице регистрации.\n\n"
        "Если вы не регистрировались на Show2Go — просто игнорируйте это письмо."
    )
    html = _layout(
        _card(
            _logo()
            + _h1("Код подтверждения")
            + _p("Введите этот код на странице регистрации.")
            + _code_box(code)
            + _p("Если вы не регистрировались на Show2Go — просто игнорируйте это письмо.", muted=True),
            top_border=_ACCENT,
        )
    )
    return subject, text, html


def already_registered_email(base_url: str) -> tuple[str, str, str]:
    """Повторная регистрация на занятый email."""
    url = f"{base_url}/auth/login"
    subject = "Попытка регистрации — Show2Go"
    text = (
        "Кто-то попытался зарегистрироваться на Show2Go с вашим email.\n\n"
        f"Если это вы — просто войдите: {url}\n"
        "Забыли пароль? Восстановите его на странице входа.\n\n"
        "Если вы этого не делали — просто игнорируйте это письмо."
    )
    html = _layout(
        _card(
            _logo()
            + _h1("Этот email уже зарегистрирован")
            + _p("Кто-то попытался зарегистрироваться на Show2Go с вашим email. "
                 "Если это вы — просто войдите в аккаунт.")
            + _button(url, "Войти в Show2Go")
            + _p("Забыли пароль? Восстановите его на странице входа. "
                 "Если вы этого не делали — просто игнорируйте это письмо.", muted=True),
            top_border=_ROSE,
        )
    )
    return subject, text, html


def password_reset_email(base_url: str, token: str) -> tuple[str, str, str]:
    """Ссылка сброса пароля."""
    link = f"{base_url}/auth/reset-password?token={token}"
    subject = "Смена пароля — Show2Go"
    text = (
        f"Для смены пароля перейдите по ссылке:\n\n{link}\n\n"
        "Ссылка действует 60 минут. Если вы не запрашивали смену — игнорируйте письмо."
    )
    html = _layout(
        _card(
            _logo()
            + _h1("Смена пароля")
            + _p("Нажмите кнопку, чтобы задать новый пароль. Ссылка действует 60 минут.")
            + _button(link, "Задать новый пароль")
            + _p("Если вы не запрашивали смену пароля — просто игнорируйте это письмо.", muted=True),
            top_border=_ACCENT,
        )
    )
    return subject, text, html


def organizer_request_approved_email(brand_name: str) -> tuple[str, str, str]:
    """Заявка организатора одобрена."""
    subject = "Заявка одобрена — Show2Go"
    text = (
        f"Поздравляем! Ваша заявка на статус организатора «{brand_name}» одобрена.\n\n"
        "Теперь вы можете создавать и публиковать события на платформе."
    )
    html = _layout(
        _card(
            _logo()
            + _h1("Заявка одобрена 🎉")
            + _p(f"Поздравляем! Ваша заявка на статус организатора "
                 f"<strong>«{brand_name}»</strong> одобрена.")
            + _p("Теперь вы можете создавать и публиковать события на платформе.")
            + _p("Каждое событие проходит модерацию — обычно это быстро.", muted=True),
            top_border=_ACCENT,
        )
    )
    return subject, text, html


def organizer_request_rejected_email(comment: str | None) -> tuple[str, str, str]:
    """Заявка организатора отклонена."""
    subject = "Заявка отклонена — Show2Go"
    reason_text = f"Причина: {comment}\n\n" if comment else ""
    text = (
        "К сожалению, ваша заявка на статус организатора отклонена.\n\n"
        f"{reason_text}"
        "Вы можете подать заявку повторно после устранения замечаний."
    )
    reason_html = _p(f"Причина: {comment}") if comment else ""
    html = _layout(
        _card(
            _logo()
            + _h1("Заявка отклонена")
            + _p("К сожалению, ваша заявка на статус организатора отклонена.")
            + reason_html
            + _p("Вы можете подать заявку повторно после устранения замечаний.", muted=True),
            top_border=_ROSE,
        )
    )
    return subject, text, html


def refund_confirmed_email(event_title: str | None, amount_rub: str, comment: str | None = None) -> tuple[str, str, str]:
    """Заявка на возврат подтверждена."""
    ev = f"«{event_title}»" if event_title else "билета"
    subject = "Возврат подтверждён — Show2Go"
    comment_text = f"Комментарий: {comment}\n\n" if comment else ""
    text = (
        f"Ваша заявка на возврат {ev} подтверждена.\n\n"
        f"Сумма возврата: {amount_rub} ₽ вернётся на карту, ShowCash — на баланс.\n\n"
        f"{comment_text}"
        "Билет аннулирован."
    )
    comment_html = _p(f"Комментарий: {comment}") if comment else ""
    html = _layout(
        _card(
            _logo()
            + _h1("Возврат подтверждён")
            + _p(f"Ваша заявка на возврат {ev} подтверждена.")
            + _p(f"Сумма возврата <strong>{amount_rub} ₽</strong> вернётся на карту, "
                 f"ShowCash — на баланс. Билет аннулирован.")
            + comment_html,
            top_border=_ACCENT,
        )
    )
    return subject, text, html


def refund_rejected_email(event_title: str | None, comment: str | None) -> tuple[str, str, str]:
    """Заявка на возврат отклонена."""
    ev = f"«{event_title}»" if event_title else "билета"
    subject = "Заявка на возврат отклонена — Show2Go"
    reason_text = f"Причина: {comment}\n\n" if comment else ""
    text = (
        f"К сожалению, ваша заявка на возврат {ev} отклонена.\n\n"
        f"{reason_text}"
        "По вопросам обратитесь в поддержку."
    )
    reason_html = _p(f"Причина: {comment}") if comment else ""
    html = _layout(
        _card(
            _logo()
            + _h1("Заявка на возврат отклонена")
            + _p(f"К сожалению, ваша заявка на возврат {ev} отклонена.")
            + reason_html
            + _p("По вопросам обратитесь в поддержку.", muted=True),
            top_border=_ROSE,
        )
    )
    return subject, text, html
