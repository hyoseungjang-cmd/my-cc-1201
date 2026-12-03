"""카드 마스터 자동 수신함용 암호화.
사용: python3 ibx_send.py <payload.json> <pub.json> <out_blob.json>
pub.json = 서버 'pub' 문서 내용 {"k":"cmibx1","pub":{kty,crv,x,y}}
"""
import sys, json, gzip, base64, os
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def b64u_dec(s): return base64.urlsafe_b64decode(s + '=' * (-len(s) % 4))
def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b'=').decode()

payload = open(sys.argv[1], 'rb').read()
json.loads(payload)
pub = json.load(open(sys.argv[2]))
assert pub.get('k') == 'cmibx1'
j = pub['pub']
x = int.from_bytes(b64u_dec(j['x']), 'big'); y = int.from_bytes(b64u_dec(j['y']), 'big')
peer = ec.EllipticCurvePublicNumbers(x, y, ec.SECP256R1()).public_key()
eph = ec.generate_private_key(ec.SECP256R1())
shared = eph.exchange(ec.ECDH(), peer)
key = HKDF(algorithm=hashes.SHA256(), length=32, salt=b'card-master-inbox', info=b'v1').derive(shared)
iv = os.urandom(12)
ct = AESGCM(key).encrypt(iv, gzip.compress(payload), None)
en = eph.public_key().public_numbers()
epk = {'kty': 'EC', 'crv': 'P-256', 'x': b64u(en.x.to_bytes(32, 'big')), 'y': b64u(en.y.to_bytes(32, 'big'))}
blob = {'k': 'cmibx1', 'epk': epk, 'z': 1, 'iv': base64.b64encode(iv).decode(), 'ct': base64.b64encode(ct).decode()}
json.dump(blob, open(sys.argv[3], 'w'))
print('blob bytes', len(json.dumps(blob)))
