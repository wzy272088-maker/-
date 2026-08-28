import os
import json
import hashlib
import hmac
import time
import requests
from flask import Flask, request, jsonify, render_template_string
import html

app = Flask(__name__)

BOT_TOKEN = ''
BINANCE_API_KEY = ''
BINANCE_SECRET_KEY = ''
BINANCE_MERCHANT_ID = ''
RUBLES_PER_USDT = 100
DEV_RIGHTS = '@Fp_h9'

os.makedirs("EMILS_X_V_44", exist_ok=True)
os.makedirs("data_X_V_44/txt", exist_ok=True)


def bot(method, datas=None):
    if datas is None:
        datas = {}
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    try:
        response = requests.post(url, data=datas)
        return response.json()
    except Exception:
        return {}


def verify_binance_transaction(txid):
    timestamp = int(time.time() * 1000)
    start_time = timestamp - (7 * 24 * 60 * 60 * 1000)

    query_string = f"timestamp={timestamp}&startTime={start_time}&limit=100"
    signature = hmac.new(
        BINANCE_SECRET_KEY.encode('utf-8'),
        query_string.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()

    url = f"https://api.binance.com/sapi/v1/pay/transactions?{query_string}&signature={signature}"

    headers = {
        'X-MBX-APIKEY': BINANCE_API_KEY
    }

    try:
        response = requests.get(url, headers=headers)
        http_code = response.status_code

        if http_code != 200:
            return {'success': False, 'error': f"خطأ في الاتصال بباينانس (كود {http_code})"}

        data = response.json()

        if 'data' in data and isinstance(data['data'], list):
            txid_string = str(txid).strip()

            for transaction in data['data']:
                api_orderId = str(transaction.get('orderId', ''))
                api_txId = str(transaction.get('txId', ''))
                api_transactionId = str(transaction.get('transactionId', ''))

                if api_orderId == txid_string or api_txId == txid_string or api_transactionId == txid_string:
                    currency = str(transaction.get('currency', 'UNKNOWN')).upper()
                    amount = float(transaction.get('amount', 0))

                    if currency == 'USDT':
                        if amount < 0.001:
                            return {'success': False, 'error': 'المبلغ المحول أقل من الحد الأدنى (0.001 USDT)'}
                        return {'success': True, 'amount': amount, 'currency': 'USDT', 'txid': txid_string}
                    else:
                        return {'success': False, 'error': f"تم العثور على المعاملة، لكن العملة ليست USDT!\nالعملة المحولة: {currency}"}

            return {'success': False, 'error': "لم يتم العثور على الرقم. تأكد من صحة رقم العملية."}

        return {'success': False, 'error': 'باينانس أرجعت بيانات غير مفهومة.'}
    except Exception:
        return {'success': False, 'error': 'حدث خطأ في الاتصال بباينانس'}


@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        data = request.get_json()

        if data and data.get('action') == 'verify_binance_X_V_44':
            txid = data.get('txid', '').strip()
            emil = data.get('emil', '')

            if not txid:
                return jsonify({'success': False, 'message': '❌ الرجاء إدخال رقم العملية (TXID)'})

            used_txids_file = "data_X_V_44/txt/used_txids_X_V_44.json"
            if not os.path.exists(used_txids_file):
                with open(used_txids_file, 'w') as f:
                    json.dump([], f)

            with open(used_txids_file, 'r') as f:
                used_txids = json.load(f) if os.path.getsize(used_txids_file) > 0 else []

            if txid in used_txids:
                return jsonify({'success': False, 'message': '❌ هذا المعرف (TXID) تم استخدامه من قبل!'})

            result = verify_binance_transaction(txid)

            if result['success']:
                actual_amount_usdt = result['amount']
                rubles_amount = actual_amount_usdt * RUBLES_PER_USDT

                used_txids.append(txid)
                with open(used_txids_file, 'w') as f:
                    json.dump(used_txids, f)

                os.makedirs(f"EMILS_X_V_44/{emil}", exist_ok=True)

                points_file = f"EMILS_X_V_44/{emil}/points_X_V_44.txt"
                current_balance = 0
                if os.path.exists(points_file):
                    with open(points_file, 'r') as f:
                        try:
                            current_balance = float(f.read())
                        except:
                            current_balance = 0

                new_balance = current_balance + rubles_amount
                with open(points_file, 'w') as f:
                    f.write(str(new_balance))

                price_file = f"EMILS_X_V_44/{emil}/price_X_V_44.json"
                buys_price = []
                if os.path.exists(price_file):
                    with open(price_file, 'r') as f:
                        try:
                            buys_price = json.load(f)
                        except:
                            buys_price = []

                buys_price.append({
                    'id': txid,
                    'price': rubles_amount,
                    'usdt': actual_amount_usdt,
                    'status': 1,
                    'via': 'BinancePay',
                    'time': int(time.time()),
                    'rights': DEV_RIGHTS
                })

                with open(price_file, 'w') as f:
                    json.dump(buys_price, f)

                success_text = f"✅ <b>تم تأكيد الدفع بنجاح!</b>\n\n"
                success_text += f"💵 <b>المبلغ:</b> <code>{actual_amount_usdt}</code> USDT\n"
                success_text += f"💰 <b>أضيف لرصيدك:</b> <code>{rubles_amount}</code> روبل\n"
                success_text += f"💳 <b>الرصيد الكلي:</b> <code>{new_balance}</code> روبل\n"
                success_text += f"🔖 <b>العملية:</b> <code>{txid}</code>\n\n"
                success_text += f"👨‍💻 <b>تطوير:</b> {DEV_RIGHTS}"

                bot('sendMessage', {
                    'chat_id': emil,
                    'text': success_text,
                    'parse_mode': 'HTML'
                })

                return jsonify({
                    'success': True,
                    'message': f"✅ تم شحن {actual_amount_usdt} USDT بنجاح!"
                })
            else:
                return jsonify({
                    'success': False,
                    'message': f"❌ {result['error']}"
                })

    if request.method == 'GET':
        user_emil = request.args.get('user', '')

        html_content = f'''
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <meta name="author" content="@Fp_h9">
    <title>شحن الرصيد - @Fp_h9</title>
    <link href="https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;700;800&display=swap" rel="stylesheet">
    <style>
        :root {{
            --binance-yellow: #F3BA2F;
            --bg-dark: #0b0e11;
            --card-bg: rgba(30, 35, 41, 0.7);
            --input-bg: rgba(43, 49, 57, 0.8);
            --text-main: #EAECEF;
            --text-muted: #848E9C;
            --success: #0ECB81;
            --danger: #F6465D;
        }}

        * {{ margin: 0; padding: 0; box-sizing: border-box; font-family: 'Tajawal', sans-serif; }}
        
        body {{ 
            background: radial-gradient(circle at 50% -20%, #2b3139 0%, var(--bg-dark) 80%);
            color: var(--text-main); 
            min-height: 100vh; 
            display: flex; 
            align-items: center; 
            justify-content: center; 
            padding: 20px;
        }}

        .container {{
            width: 100%;
            max-width: 400px;
        }}

        .glass-card {{
            background: var(--card-bg);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid rgba(255, 255, 255, 0.05);
            border-radius: 28px;
            padding: 30px 24px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.4);
            animation: fadeIn 0.5s ease-out;
        }}

        @keyframes fadeIn {{
            from {{ opacity: 0; transform: translateY(20px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}

        .header {{ text-align: center; margin-bottom: 25px; }}
        .header-icon {{
            width: 60px; height: 60px;
            background: rgba(243, 186, 47, 0.1);
            border-radius: 50%;
            display: flex; align-items: center; justify-content: center;
            margin: 0 auto 15px;
            color: var(--binance-yellow);
            font-size: 28px;
            border: 1px solid rgba(243, 186, 47, 0.2);
        }}
        .header h1 {{ font-size: 24px; font-weight: 800; margin-bottom: 5px; color: #fff; }}
        .header p {{ color: var(--text-muted); font-size: 14px; }}

        .rate-badge {{
            background: rgba(243, 186, 47, 0.1);
            color: var(--binance-yellow);
            padding: 10px 15px;
            border-radius: 14px;
            text-align: center;
            font-weight: 700;
            font-size: 15px;
            margin-bottom: 25px;
            border: 1px dashed rgba(243, 186, 47, 0.3);
            display: flex; justify-content: center; align-items: center; gap: 8px;
        }}

        .calc-section {{
            background: var(--input-bg);
            border-radius: 20px;
            padding: 20px;
            text-align: center;
            margin-bottom: 20px;
            border: 1px solid rgba(255, 255, 255, 0.03);
            transition: 0.3s;
        }}
        .calc-section:focus-within {{ border-color: rgba(243, 186, 47, 0.5); box-shadow: 0 0 15px rgba(243, 186, 47, 0.1); }}

        .calc-label {{ color: var(--text-muted); font-size: 13px; margin-bottom: 10px; display: block; font-weight: 500; }}
        
        .input-group {{ position: relative; display: flex; align-items: center; justify-content: center; }}
        .input-usdt {{
            width: 100%;
            background: transparent;
            border: none;
            color: var(--binance-yellow);
            font-size: 40px;
            font-weight: 800;
            text-align: center;
            outline: none;
        }}
        .input-usdt::placeholder {{ color: rgba(243, 186, 47, 0.2); }}
        .currency-tag {{ position: absolute; left: 10px; color: var(--text-muted); font-weight: 700; }}

        .min-alert {{ font-size: 11px; color: var(--text-muted); margin-top: 5px; }}

        .result-box {{ margin-top: 15px; padding-top: 15px; border-top: 1px dashed rgba(255, 255, 255, 0.1); }}
        .result-text {{ color: var(--text-main); font-size: 16px; font-weight: 500; }}
        .result-amount {{ color: var(--success); font-size: 22px; font-weight: 800; margin-right: 5px; }}

        .step-label {{ color: #fff; font-size: 15px; font-weight: 700; margin-bottom: 10px; display: flex; align-items: center; gap: 8px; }}
        .step-num {{
            background: var(--binance-yellow); color: var(--bg-dark);
            width: 22px; height: 22px; border-radius: 50%;
            display: flex; align-items: center; justify-content: center;
            font-size: 12px; font-weight: 800;
        }}

        .copy-wrapper {{ display: flex; margin-bottom: 20px; background: var(--input-bg); border-radius: 16px; border: 1px solid rgba(255,255,255,0.05); overflow: hidden; padding: 5px; }}
        .copy-input {{ flex: 1; background: transparent; border: none; padding: 0 15px; color: var(--binance-yellow); font-size: 18px; font-weight: 700; outline: none; }}
        .copy-btn {{ background: rgba(255,255,255,0.05); color: #fff; border: none; border-radius: 12px; padding: 12px 20px; font-weight: 700; font-size: 14px; cursor: pointer; transition: 0.2s; }}
        .copy-btn:active {{ background: rgba(255,255,255,0.1); transform: scale(0.95); }}

        .txid-input {{ width: 100%; background: var(--input-bg); border: 1px solid rgba(255,255,255,0.05); border-radius: 16px; padding: 18px; color: #fff; font-size: 15px; outline: none; transition: 0.3s; margin-bottom: 20px; }}
        .txid-input:focus {{ border-color: var(--binance-yellow); background: rgba(43, 49, 57, 0.95); }}
        .txid-input::placeholder {{ color: #5e6673; }}

        .btn-submit {{
            width: 100%;
            background: var(--binance-yellow);
            color: var(--bg-dark);
            border: none;
            border-radius: 16px;
            padding: 18px;
            font-size: 18px;
            font-weight: 800;
            cursor: pointer;
            transition: all 0.2s;
            box-shadow: 0 8px 20px rgba(243, 186, 47, 0.2);
            position: relative;
            overflow: hidden;
        }}
        .btn-submit:active {{ transform: translateY(2px); box-shadow: 0 4px 10px rgba(243, 186, 47, 0.2); }}
        .btn-submit:disabled {{ background: #3b4046; color: #76808f; cursor: not-allowed; box-shadow: none; transform: none; }}

        .status {{ margin-top: 15px; padding: 15px; border-radius: 12px; text-align: center; font-size: 14px; font-weight: 700; display: none; animation: fadeIn 0.3s ease; }}
        .status.success {{ background: rgba(14, 203, 129, 0.1); color: var(--success); border: 1px solid rgba(14, 203, 129, 0.2); display: block; }}
        .status.error {{ background: rgba(246, 70, 93, 0.1); color: var(--danger); border: 1px solid rgba(246, 70, 93, 0.2); display: block; }}
        .status.pending {{ background: rgba(243, 186, 47, 0.1); color: var(--binance-yellow); border: 1px solid rgba(243, 186, 47, 0.2); display: block; }}
        .rights-footer {{ text-align: center; margin-top: 15px; color: var(--text-muted); font-size: 12px; font-weight: bold; }}
        .rights-footer a {{ color: var(--binance-yellow); text-decoration: none; }}
    </style>
</head>
<body>

<div class="container">
    <div class="glass-card">
        
        <div class="header">
            <div class="header-icon">💳</div>
            <h1>إيداع فوري</h1>
            <p>سريع، آمن، ومباشر عبر Binance Pay</p>
        </div>

        <div class="rate-badge">
            ⚡ 1 USDT = {RUBLES_PER_USDT} روبل
        </div>

        <div class="calc-section">
            <label class="calc-label">المبلغ المراد شحنه</label>
            <div class="input-group">
                <input type="number" id="usdtAmount" class="input-usdt" placeholder="0.000" min="0.001" step="0.001" oninput="calculate()">
                <span class="currency-tag">USDT</span>
            </div>
            <div class="min-alert">الحد الأدنى: 0.001 USDT | لا يوجد حد أقصى</div>
            
            <div class="result-box">
                <span class="result-text">رصيدك سيصبح:</span>
                <span class="result-amount" id="rubResult">0</span>
                <span class="result-text">روبل</span>
            </div>
        </div>

        <div class="step-label"><div class="step-num">1</div> حول المبلغ لـ Pay ID التالي:</div>
        <div class="copy-wrapper">
            <input type="text" id="payId" class="copy-input" value="{BINANCE_MERCHANT_ID}" readonly>
            <button class="copy-btn" onclick="copyId()" id="btnCopy">نسخ</button>
        </div>

        <div class="step-label"><div class="step-num">2</div> ضع رقم العملية للتحقق:</div>
        <input type="text" id="txid" class="txid-input" placeholder="أدخل معرّف الطلب أو الـ TXID" autocomplete="off">

        <input type="hidden" id="userEmil" value="{html.escape(user_emil)}">

        <button class="btn-submit" id="verifyBtn" onclick="verifyPayment()">تأكيد وإضافة الرصيد</button>
        
        <div id="status" class="status"></div>

        <div class="rights-footer">
            Powered By <a href="https://t.me/Fp_h9" target="_blank">@Fp_h9</a>
        </div>
    </div>
</div>

<script src="https://telegram.org/js/telegram-web-app.js"></script>
<script>
    const tg = window.Telegram.WebApp;
    tg.expand();
    
    tg.setHeaderColor('#0b0e11');
    tg.setBackgroundColor('#0b0e11');

    const rate = {RUBLES_PER_USDT};
    
    function calculate() {{
        let usdt = document.getElementById('usdtAmount').value;
        if(usdt === "" || usdt < 0) usdt = 0;
        
        let rub = (usdt * rate);
        document.getElementById('rubResult').innerText = rub > 0 ? parseFloat(rub.toFixed(2)) : '0';
    }}

    function copyId() {{
        const payId = document.getElementById('payId');
        payId.select();
        document.execCommand('copy');
        
        const btn = document.getElementById('btnCopy');
        btn.innerText = '✅ تم';
        btn.style.color = '#0ECB81';
        
        tg.HapticFeedback.impactOccurred('light');
        
        setTimeout(() => {{
            btn.innerText = 'نسخ';
            btn.style.color = '#fff';
        }}, 2000);
    }}

    function verifyPayment() {{
        const txid = document.getElementById('txid').value.trim();
        const userEmil = document.getElementById('userEmil').value;
        const statusDiv = document.getElementById('status');
        const verifyBtn = document.getElementById('verifyBtn');

        if (!txid) {{
            statusDiv.className = 'status error';
            statusDiv.innerText = '⚠️ يرجى إدخال رقم العملية (TXID)';
            tg.HapticFeedback.notificationOccurred('error');
            return;
        }}

        statusDiv.className = 'status pending';
        statusDiv.innerText = '⏳ جاري التحقق من شبكة Binance...';
        verifyBtn.disabled = true;
        verifyBtn.innerText = 'جاري التحقق...';
        tg.HapticFeedback.impactOccurred('medium');

        fetch(window.location.href, {{
            method: 'POST',
            headers: {{ 'Content-Type': 'application/json' }},
            body: JSON.stringify({{ action: 'verify_binance_X_V_44', txid: txid, emil: userEmil }})
        }})
        .then(res => res.json())
        .then(data => {{
            if (data.success) {{
                statusDiv.className = 'status success';
                statusDiv.innerText = data.message;
                verifyBtn.innerText = '✅ تمت الإضافة';
                verifyBtn.style.background = '#0ECB81';
                verifyBtn.style.color = '#fff';
                tg.HapticFeedback.notificationOccurred('success');
                
                setTimeout(() => {{
                    tg.close();
                }}, 3000);
            }} else {{
                statusDiv.className = 'status error';
                statusDiv.innerText = data.message;
                verifyBtn.disabled = false;
                verifyBtn.innerText = 'إعادة المحاولة';
                tg.HapticFeedback.notificationOccurred('error');
            }}
        }})
        .catch(err => {{
            statusDiv.className = 'status error';
            statusDiv.innerText = '❌ حدث خطأ في الاتصال بالسيرفر.';
            verifyBtn.disabled = false;
            verifyBtn.innerText = 'تأكيد وإضافة الرصيد';
        }});
    }}
</script>
</body>
</html>
'''
        return render_template_string(html_content)

    return '', 404


@app.route(f'/{BOT_TOKEN}', methods=['POST'])
def webhook():
    data = request.get_json()

    if 'message' in data:
        message = data['message']
        chat_id = message['chat']['id']
        text = message.get('text', '')
        emil = message['from']['id']

        os.makedirs(f"EMILS_X_V_44/{emil}", exist_ok=True)

        points_file = f"EMILS_X_V_44/{emil}/points_X_V_44.txt"
        if not os.path.exists(points_file):
            with open(points_file, 'w') as f:
                f.write("0")

        if text == '/start':
            protocol = 'https' if request.is_secure else 'http'
            webapp_url = f"{protocol}://{request.host}/?webapp_X_V_44=1&user={emil}"

            with open(points_file, 'r') as f:
                current_balance = f.read()

            text_start = f"👋 <b>مرحباً بك في نظام الشحن الفوري!</b>\n\n"
            text_start += f"💎 <b>رصيدك الحالي:</b> <code>{current_balance}</code> روبل\n"
            text_start += f"💱 <b>سعر الصرف:</b> 1$ = 100 روبل\n\n"
            text_start += f"👇 اضغط على الزر أدناه لفتح واجهة الشحن المباشر.\n\n"
            text_start += f"👨‍💻 <b>تطوير:</b> {DEV_RIGHTS}"

            keyboard = {
                'inline_keyboard': [
                    [
                        {'text': '🚀 فتح واجهة الشحن', 'web_app': {'url': webapp_url}}
                    ]
                ]
            }

            bot('sendMessage', {
                'chat_id': chat_id,
                'text': text_start,
                'parse_mode': 'HTML',
                'reply_markup': json.dumps(keyboard)
            })
            return jsonify({'ok': True})

    return jsonify({'ok': True})


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)