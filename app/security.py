import hashlib
import secrets
import time
from urllib.parse import urlparse
import base58
import jwt
from nacl.signing import VerifyKey
from nacl.exceptions import BadSignatureError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from .config import get_settings
from .models import Challenge, RateBucket, uid
from .providers import valid_pubkey

bearer = HTTPBearer(auto_error=False)


def rate_limit(db, identity, scope, limit):
    """Shared fixed-minute limit. Hashed identity, atomic increment on both supported DBs."""
    window = int(time.time()) // 60
    key = hashlib.sha256(f"{scope}:{identity}".encode()).hexdigest()
    try:
        with db.begin_nested():
            db.add(RateBucket(key=key, window=window, count=0))
            db.flush()
    except IntegrityError:
        pass
    result = db.execute(
        update(RateBucket)
        .where(RateBucket.key == key, RateBucket.window == window, RateBucket.count < limit)
        .values(count=RateBucket.count + 1)
    )
    db.commit()
    if result.rowcount != 1:
        raise HTTPException(429, "Rate limit exceeded", headers={"Retry-After": "60"})


def new_challenge(db, wallet):
    if not valid_pubkey(wallet):
        raise HTTPException(422, "Wallet must be a base58 Solana public key")
    settings = get_settings()
    origin = settings.public_origin.rstrip("/")
    identifier, nonce, now = uid(), secrets.token_hex(24), int(time.time())
    # Sign-In With Solana-style message; sign these exact UTF-8 bytes with signMessage.
    message = (
        f"{urlparse(origin).netloc} wants you to sign in with your Solana account:\n{wallet}\n\n"
        "Sign in to Stracker to manage price alerts. No transaction or spending permission.\n\n"
        f"URI: {origin}\nVersion: 1\nChain ID: solana:mainnet\nNonce: {nonce}\n"
        f"Issued At: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(now))}\n"
        f"Expiration Time: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(now + 300))}\nRequest ID: {identifier}"
    )
    row = Challenge(id=identifier, wallet=wallet, message=message, expires_at=now + 300)
    db.add(row)
    db.commit()
    return {
        "challenge_id": identifier,
        "message": message,
        "expires_at": now + 300,
        "signature_encoding": "base58",
    }


def verify_challenge(db, challenge_id, signature):
    now = int(time.time())
    row = db.get(Challenge, challenge_id)
    if not row or row.used or row.expires_at <= now:
        raise HTTPException(401, "Challenge invalid, expired, or already used")
    try:
        raw = base58.b58decode(signature)
        if len(raw) != 64:
            raise ValueError()
        VerifyKey(base58.b58decode(row.wallet)).verify(row.message.encode(), raw)
    except (ValueError, BadSignatureError, TypeError):
        raise HTTPException(401, "Invalid wallet signature") from None
    claimed = db.execute(
        update(Challenge)
        .where(Challenge.id == row.id, Challenge.used.is_(False), Challenge.expires_at > now)
        .values(used=True)
    )
    if claimed.rowcount != 1:
        db.rollback()
        raise HTTPException(401, "Challenge already consumed")
    db.commit()
    settings = get_settings()
    token = jwt.encode(
        {
            "sub": row.wallet,
            "iat": now,
            "exp": now + settings.jwt_ttl_seconds,
            "iss": "paritylens",
            "aud": "paritylens-api",
            "jti": uid(),
        },
        settings.jwt_secret.get_secret_value(),
        algorithm="HS256",
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": settings.jwt_ttl_seconds,
        "wallet": row.wallet,
    }


def current_wallet(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if not credentials:
        raise HTTPException(401, "Wallet authentication required")
    try:
        claims = jwt.decode(
            credentials.credentials,
            get_settings().jwt_secret.get_secret_value(),
            algorithms=["HS256"],
            audience="paritylens-api",
            issuer="paritylens",
            options={"require": ["exp", "iat", "sub", "jti"]},
        )
        if not valid_pubkey(claims["sub"]):
            raise ValueError()
        return claims["sub"]
    except (jwt.PyJWTError, ValueError):
        raise HTTPException(401, "Invalid or expired session") from None
