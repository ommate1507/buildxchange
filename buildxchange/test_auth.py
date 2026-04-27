import requests

base = 'http://127.0.0.1:8000/api'
email = 'testuser+copilot@example.com'

print('=== SEND OTP ===')
resp = requests.post(f'{base}/auth/email-otp/send', json={'email': email})
print(f'Status: {resp.status_code}')
print(f'Response: {resp.text}')
if not resp.ok:
    exit(1)

body = resp.json()
otp = body.get('dev_otp')
if not otp:
    print('ERROR: No dev_otp returned')
    exit(1)

print(f'OTP: {otp}')

print('\n=== VERIFY OTP ===')
resp2 = requests.post(f'{base}/auth/email-otp/verify', json={'email': email, 'otp': otp})
print(f'Status: {resp2.status_code}')
print(f'Response: {resp2.text}')
if not resp2.ok:
    exit(1)

token = resp2.json().get('token')
print(f'Token: {token}')

print('\n=== REGISTER ===')
payload = {
    'role': 'buyer',
    'name': 'Test User',
    'email': email,
    'phone': '9876543210',
    'password': 'TestPass123!',
    'lat': 18.5,
    'lng': 73.8,
    'city': 'Pune',
    'state': 'MH',
    'pincode': '411038',
    'site_name': 'Test Site',
    'site_address': 'Test Address',
    'construction_type': 'residential',
    'verify_token': token
}
resp3 = requests.post(f'{base}/auth/register', json=payload)
print(f'Status: {resp3.status_code}')
print(f'Response: {resp3.text}')
if not resp3.ok:
    exit(1)

print('\n=== LOGIN ===')
login_data = {'username': email, 'password': 'TestPass123!'}
resp4 = requests.post(f'{base}/auth/login', data=login_data)
print(f'Status: {resp4.status_code}')
print(f'Response: {resp4.text}')

print('\n=== SUCCESS ===')