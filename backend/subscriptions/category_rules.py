from decimal import Decimal

CATEGORY_RULES = [
    ("Work", ["openai", "chatgpt", "github", "notion", "figma", "canva", "slack", "zoom", "microsoft", "adobe"]),
    ("Entertainment", ["netflix", "spotify", "youtube", "prime video", "amazon prime", "go3", "shortcut", "disney", "hbo", "discord", "patreon", "twitch"]),
    ("Cloud", ["icloud", "google one", "dropbox", "drive", "storage", "onedrive"]),
    ("Telecom", ["tele2", "lmt", "bite", "tet", "balticom", "baltcom"]),
    ("Education", ["coursera", "udemy", "edx", "skillshare", "duolingo", "brilliant", "linkedin learning"]),
    ("Gaming", ["steam", "xbox", "playstation", "nintendo", "epic games", "geforce", "nvidia"]),
    ("Utilities", ["elektrum", "latvenergo", "gas", "electricity", "utility"]),
]


def classify_subscription_name(name):
    text = (name or "").lower()
    for category, keywords in CATEGORY_RULES:
        if any(keyword in text for keyword in keywords):
            return category
    return "Other"


def monthly_price(subscription):
    price = Decimal(subscription.price or 0)
    if subscription.billing_period == "yearly":
        return price / Decimal("12")
    if subscription.billing_period == "weekly":
        return price * Decimal("52") / Decimal("12")
    return price
