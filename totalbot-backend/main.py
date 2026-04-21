from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import stripe
import redis
import os
from datetime import datetime

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ======================
# CHAVES VINDAS DE VARIÁVEIS DE AMBIENTE (SEGURAS)
# ======================
STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET")
REDIS_URL = os.getenv("REDIS_URL")

# Verificar se as chaves existem (evita erro silencioso)
if not STRIPE_SECRET_KEY:
    raise Exception("ERRO: STRIPE_SECRET_KEY não configurada")
if not STRIPE_WEBHOOK_SECRET:
    raise Exception("ERRO: STRIPE_WEBHOOK_SECRET não configurada")
if not REDIS_URL:
    raise Exception("ERRO: REDIS_URL não configurada")

stripe.api_key = STRIPE_SECRET_KEY
redis_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)

# ======================
# MAPEAMENTO DE PREÇOS
# ======================
PRICE_TO_PLAN = {
    "price_6oU5kD8hReh0alN2Wy8k80d": {"name": "Over Limite FT", "period": "monthly"},
    "price_28E3cvdCbc8SctV2Wy8k80e": {"name": "Over Limite FT", "period": "quarterly"},
    "price_dRm6oH2XxdcWalN7cO8k80f": {"name": "Over Limite FT", "period": "semester"},
    "price_bJecN52Xx8WG9hJeFg8k80g": {"name": "Over Limite FT", "period": "yearly"},
    "price_5kQ14nbu38WG65xbt48k80h": {"name": "Quero Gol", "period": "monthly"},
    "price_4gM3cv2Xxa0K2Tl8gS8k80i": {"name": "Quero Gol", "period": "quarterly"},
    "price_9B64gz7dN3CmdxZdBc8k80j": {"name": "Quero Gol", "period": "semester"},
    "price_eVq00jdCbdcW8dFdBc8k80k": {"name": "Quero Gol", "period": "yearly"},
    "price_4gMaEXapZ1ue0Ld7cO8k80l": {"name": "Over 1.5 in Live", "period": "monthly"},
    "price_fZu9AT55F1ue3Xp2Wy8k80m": {"name": "Over 1.5 in Live", "period": "quarterly"},
    "price_8x29ATfKj0qa65x2Wy8k80n": {"name": "Over 1.5 in Live", "period": "semester"},
    "price_28E5kDbu32yi2TlfJk8k80o": {"name": "Over 1.5 in Live", "period": "yearly"},
    "price_9B6dR9bu37SCbpR54G8k80p": {"name": "TotalCanto HT", "period": "monthly"},
    "price_8x27sLfKjfl41Ph9kW8k80q": {"name": "TotalCanto HT", "period": "quarterly"},
    "price_fZu14napZb4O65xfJk8k80r": {"name": "TotalCanto HT", "period": "semester"},
    "price_dRm14napZb4O65xfJk8k80s": {"name": "TotalCanto HT", "period": "yearly"},
    "price_8x200j55Fc8S2Tl7cO8k80t": {"name": "TotalCanto FT", "period": "monthly"},
    "price_3cIdR92Xx7SCdxZeFg8k80u": {"name": "TotalCanto FT", "period": "quarterly"},
    "price_eVqcN58hR8WG3Xpcx88k80v": {"name": "TotalCanto FT", "period": "semester"},
    "price_bJe6oHfKjeh00LdgNo8k80w": {"name": "TotalCanto FT", "period": "yearly"},
    "price_bJe5kDfKj8WG9hJcx88k80x": {"name": "Momentum of Gol", "period": "monthly"},
    "price_14AfZh41B0qagKbdBc8k80y": {"name": "Momentum of Gol", "period": "quarterly"},
    "price_28EaEX7dN1ue9hJdBc8k80z": {"name": "Momentum of Gol", "period": "semester"},
    "price_7sYfZh2Xx3Cm2Tl0Oq8k80A": {"name": "Momentum of Gol", "period": "yearly"},
}

COMBO_MAPPING = {
    "price_cNifZh7dN1uedxZfJk8k80B": {"name": "Bundle Gols", "bots": ["Quero Gol", "Over 1.5 in Live", "Over Limite FT"]},
    "price_14AfZh41B0qagKbdBc8k80y": {"name": "Bundle Gols", "bots": ["Quero Gol", "Over 1.5 in Live", "Over Limite FT"]},
    "price_28EaEX7dN1ue9hJdBc8k80z": {"name": "Bundle Gols", "bots": ["Quero Gol", "Over 1.5 in Live", "Over Limite FT"]},
    "price_14A9AT9lVa0K65xdBc8k80E": {"name": "Bundle Gols", "bots": ["Quero Gol", "Over 1.5 in Live", "Over Limite FT"]},
    "price_dRmfZh2Xx5Ku2Tl54G8k80F": {"name": "Bundle Cantos", "bots": ["TotalCanto HT", "TotalCanto FT"]},
    "price_6oU3cvbu36OyeC37cO8k80G": {"name": "Bundle Cantos", "bots": ["TotalCanto HT", "TotalCanto FT"]},
    "price_cNi14n2Xxeh0eC3eFg8k80H": {"name": "Bundle Cantos", "bots": ["TotalCanto HT", "TotalCanto FT"]},
    "price_8x28wP0Ppgp8dxZ2Wy8k80I": {"name": "Bundle Cantos", "bots": ["TotalCanto HT", "TotalCanto FT"]},
    "price_7sY4gz2Xxeh065xbt48k80J": {"name": "Full Bots", "bots": ["Quero Gol", "Over 1.5 in Live", "Over Limite FT", "TotalCanto HT", "TotalCanto FT", "Momentum of Gol"]},
    "price_3cI8wPgOn2yi3Xp54G8k80K": {"name": "Full Bots", "bots": ["Quero Gol", "Over 1.5 in Live", "Over Limite FT", "TotalCanto HT", "TotalCanto FT", "Momentum of Gol"]},
    "price_3cI14n8hR6Oy1Phcx88k80L": {"name": "Full Bots", "bots": ["Quero Gol", "Over 1.5 in Live", "Over Limite FT", "TotalCanto HT", "TotalCanto FT", "Momentum of Gol"]},
    "price_6oU7sL0Ppa0KctV2Wy8k80M": {"name": "Full Bots", "bots": ["Quero Gol", "Over 1.5 in Live", "Over Limite FT", "TotalCanto HT", "TotalCanto FT", "Momentum of Gol"]},
}

# ======================
# ENDPOINTS
# ======================

@app.get("/")
async def root():
    return {"status": "online", "service": "TotalBot Backend", "timestamp": datetime.now().isoformat()}

@app.get("/health")
async def health():
    return {"status": "alive"}

@app.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")
    
    try:
        event = stripe.Webhook.construct_event(payload, sig_header, STRIPE_WEBHOOK_SECRET)
    except Exception as e:
        print(f"Erro no webhook: {e}")
        return {"status": "error"}
    
    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        customer_email = session.get("customer_email")
        
        if customer_email:
            line_items = stripe.checkout.Session.list_line_items(session["id"])
            if line_items.data:
                price_id = line_items.data[0].price.id
                print(f"💰 Compra: {customer_email} - {price_id}")
                
                if price_id in COMBO_MAPPING:
                    for bot_name in COMBO_MAPPING[price_id]["bots"]:
                        redis_client.sadd(f"access:{customer_email}", bot_name)
                    print(f"✅ Combo ativado: {customer_email}")
                elif price_id in PRICE_TO_PLAN:
                    redis_client.sadd(f"access:{customer_email}", PRICE_TO_PLAN[price_id]["name"])
                    print(f"✅ Bot ativado: {customer_email}")
                
                redis_client.expire(f"access:{customer_email}", 365 * 24 * 3600)
    
    return {"status": "success"}

@app.get("/check-access/{email}/{bot_name}")
async def check_access(email: str, bot_name: str):
    key = f"access:{email.lower()}"
    bots = redis_client.smembers(key)
    
    if bot_name.lower() in [b.lower() for b in bots]:
        return {"has_access": True}
    return {"has_access": False}

@app.get("/user-access/{email}")
async def get_user_access(email: str):
    key = f"access:{email.lower()}"
    bots = list(redis_client.smembers(key))
    return {"email": email, "bots": bots, "total": len(bots)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)