from requests import get, post, put, packages
import requests
from re import findall
from os.path import exists
import json
import os
import sys, re
import random, time
import base64
import hashlib
import urllib.parse
import uuid
import socket
import traceback

packages.urllib3.disable_warnings()
from urllib.parse import unquote

"""
new Env('wskey本地转换');
57 21,9 * * * jd_wsck.py
by:lonesomexz
"""
hadsend = True
UserAgent = ""
api_base = "/api"
ql_url = "http://127.0.0.1:5700"
proxy_url = None


def printf(text):
    print(text)
    sys.stdout.flush()


def detect_ql_base_url():
    """自动检测青龙面板可用的本地地址和端口（兼容新版5700、旧版5600及自定义端口）"""
    custom_url = os.environ.get("QL_URL", "").strip().rstrip("/")
    if custom_url:
        printf(f"使用环境变量指定的青龙地址: {custom_url}")
        return custom_url

    base_path = os.environ.get("QlBaseUrl", "").strip()
    if base_path == "/":
        base_path = ""
    elif base_path:
        if not base_path.startswith("/"):
            base_path = "/" + base_path
        base_path = base_path.rstrip("/")

    candidate_ports = []
    for env_key in ("QL_PORT", "QlPort", "PORT"):
        p = os.environ.get(env_key, "").strip()
        if p.isdigit() and p not in candidate_ports:
            candidate_ports.append(p)
    for default_port in ("5700", "5600"):
        if default_port not in candidate_ports:
            candidate_ports.append(default_port)

    for port in candidate_ports:
        try:
            with socket.create_connection(("127.0.0.1", int(port)), timeout=2):
                # 仅非 5600 端口拼接 QlBaseUrl（旧版 5600 后端无前端路径前缀）
                path_suffix = "" if port == "5600" else base_path
                detected = f"http://127.0.0.1:{port}{path_suffix}"
                printf(f"检测到青龙可用地址: {detected}")
                return detected
        except OSError:
            continue

    fallback_port = candidate_ports[0]
    fallback_url = f"http://127.0.0.1:{fallback_port}{base_path}"
    printf(f"未能探测到开放端口，默认尝试使用: {fallback_url}")
    return fallback_url


def randomuserAgent():
    global struuid, addressid, iosVer, iosV, clientVersion, iPhone, area, ADID, lng, lat
    global UserAgent
    struuid = ''.join(random.sample(
        ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j', 'k', 'l', 'm', 'n', 'o', 'p', 'q', 'r', 's', 't', 'u', 'v',
         'w', 'x', 'y', 'z', '0', '1', '2', '3', '4', '5', '6', '7', '8', '9', 'a', 'b', 'c', 'z'], 40))
    addressid = ''.join(random.sample('1234567898647', 10))
    iosVer = ''.join(random.sample(["15.1.1", "14.5.1", "14.4", "14.3", "14.2", "14.1", "14.0.1"], 1))
    iosV = iosVer.replace('.', '_')
    clientVersion = ''.join(random.sample(["10.3.0", "10.2.7", "10.2.4"], 1))
    iPhone = ''.join(random.sample(["8", "9", "10", "11", "12", "13"], 1))
    area = ''.join(random.sample('0123456789', 2)) + '_' + ''.join(random.sample('0123456789', 4)) + '_' + ''.join(
        random.sample('0123456789', 5)) + '_' + ''.join(random.sample('0123456789', 5))
    ADID = ''.join(random.sample('0987654321ABCDEF', 8)) + '-' + ''.join(
        random.sample('0987654321ABCDEF', 4)) + '-' + ''.join(random.sample('0987654321ABCDEF', 4)) + '-' + ''.join(
        random.sample('0987654321ABCDEF', 4)) + '-' + ''.join(random.sample('0987654321ABCDEF', 12))
    lng = '119.31991256596' + str(random.randint(100, 999))
    lat = '26.1187118976' + str(random.randint(100, 999))
    UserAgent = f'jdapp;iPhone;10.0.4;{iosVer};{struuid};network/wifi;ADID/{ADID};model/iPhone{iPhone},1;addressid/{addressid};appBuild/167707;jdSupportDarkMode/0;Mozilla/5.0 (iPhone; CPU iPhone OS {iosV} like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/null;supportJDSHWK/1'


def get_proxy_api(proxy_url, max_retries=15, timeout=90, retry_delay=10):
    session = requests.Session()
    for retry in range(max_retries):
        try:
            if '@' in proxy_url:
                auth_part, url_part = proxy_url.split('@', 1)
                protocol = auth_part.split('://')[0]
                auth_part = auth_part.split('://')[1]
                host = url_part
                if ':' in auth_part:
                    username, password = auth_part.split(':', 1)
                    session.auth = (username, password)
                else:
                    token = auth_part
                    token_b64 = base64.b64encode(token.encode()).decode()
                    session.headers.update({'Authorization': f'Basic {token_b64}'})
                res = session.get(f"{protocol}://{host}", verify=False, timeout=timeout)
            else:
                res = session.get(proxy_url, verify=False, timeout=timeout)
            printf(f"本次获取到的代理：{res.text}")
            proxy_ip_port = res.text.strip()
            proxy_address = f"http://{proxy_ip_port}"
            response = get("https://jd.com", proxies={"http": proxy_address, "https": proxy_address}, timeout=timeout)
            if response.status_code == 200:
                return proxy_address
        except Exception as e:
            printf(f"代理检测失败，错误信息：{e}")
        printf("代理检测失败，重新获取...")
        time.sleep(retry_delay)
    printf("无法获取可用的代理IP，尝试次数已达上限。")
    return None


def load_send():
    global send
    global hadsend
    cur_path = os.path.abspath(os.path.dirname(__file__))
    sys.path.append(cur_path)
    if os.path.exists(cur_path + "/sendNotify.py"):
        try:
            from sendNotify import send
            hadsend = True
        except Exception:
            printf("加载sendNotify.py的通知服务失败，请检查~")
            hadsend = False
    else:
        printf("加载通知服务失败,缺少sendNotify.py文件")
        hadsend = False


load_send()


def send_notification(title, content, summary):
    api_key = os.environ.get("WP_APP_TOKEN_ONE")
    uids = os.environ.get("WP_APP_MAIN_UID")
    if not api_key or not uids:
        printf("WxPusher配置不存在，无法推送")
        return
    desp = '''<section style="width: 24rem; max-width: 100%;border:none;border-style:none;margin:2.5rem auto;" id="shifu_imi_57"
    donone="shifuMouseDownPayStyle(&#39;shifu_imi_57&#39;)">
    <section
        style="margin: 0px auto;text-align: left;border: 2px solid #212122;padding: 10px 0px;box-sizing:border-box; width: 100%; display:inline-block;"
        class="ipaiban-bc">
        <section style="margin-top: 1rem; float: left; margin-left: 1rem; margin-left: 1rem; font-size: 1.3rem; font-weight: bold;">
            <p style="margin: 0; color: black">
                texttext
            </p>
        </section>
        <section style="display: block;width: 0;height: 0;clear: both;"></section>
        <section
            style="margin-top:20px; display: inline-block; border-bottom: 1px solid #212122; padding: 4px 20px; box-sizing:border-box;"
            class="ipaiban-bbc">
            <section
                style="width:25px; height:25px; border-radius:50%; background-color:#212122;display:inline-block;line-height: 25px"
                class="ipaiban-bg">
                <p style="text-align:center;font-weight:1000;margin:0">
                    <span style="color: #ffffff;font-size:20px;">📢</span>
                </p>
            </section>
            <section style="display:inline-block;padding-left:10px;vertical-align: top;box-sizing:border-box;">
            </section>
        </section>
        <section style="margin-top:0rem;padding: 0.8rem;box-sizing:border-box;">
            <p style=" line-height: 1.6rem; font-size: 1.1rem; ">
                despdesp
            </p>
        </section>
    </section>
</section>'''
    desp = desp.replace("texttext", title)
    desp = desp.replace("despdesp", content.replace("\n", '<br>'))
    payload = {
        "appToken": api_key,
        "content": desp,
        "summary": title + "\n" + summary,
        "contentType": 2,
        "uids": [uids]
    }
    try:
        res = requests.post('http://wxpusher.zjiecode.com/api/send/message', json=payload, timeout=15).json()
        if res.get("code") == 1000:
            printf("WxPusher 发送通知消息成功!")
        else:
            printf(str(res))
    except Exception as e:
        printf(f"WxPusher发送异常: {e}")


def randomstr1(num):
    randomstr = ""
    for i in range(num):
        randomstr = randomstr + random.choice("abcdefghijklmnopqrstuvwxyz0123456789")
    return randomstr


def sign_core(inarg):
    key = b'80306f4370b39fd5630ad0529f77adb6'
    mask = [0x37, 0x92, 0x44, 0x68, 0xA5, 0x3D, 0xCC, 0x7F, 0xBB, 0xF, 0xD9, 0x88, 0xEE, 0x9A, 0xE9, 0x5A]
    array = [0 for _ in range(len(inarg))]
    for i in range(len(inarg)):
        r0 = int(inarg[i])
        r2 = mask[i & 0xf]
        r4 = int(key[i & 7])
        r0 = r2 ^ r0
        r0 = r0 ^ r4
        r0 = r0 + r2
        r2 = r2 ^ r0
        r1 = int(key[i & 7])
        r2 = r2 ^ r1
        array[i] = r2 & 0xff
    return bytes(array)


def base64Encode(string):
    return base64.b64encode(string.encode("utf-8")).decode('utf-8').translate(
        str.maketrans(
            "KLMNOPQRSTABCDEFGHIJUVWXYZabcdopqrstuvwxefghijklmnyz0123456789+/",
            "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
        )
    )


def base64Decode(string):
    return base64.b64decode(
        string.translate(
            str.maketrans(
                "KLMNOPQRSTABCDEFGHIJUVWXYZabcdopqrstuvwxefghijklmnyz0123456789+/",
                "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
            )
        )
    ).decode('utf-8')


def randomeid():
    return 'eidAaf8081218as20a2GM%s7FnfQYOecyDYLcd0rfzm3Fy2ePY4UJJOeV0Ub840kG8C7lmIqt3DTlc11fB/s4qsAP8gtPTSoxu' % randomstr1(
        20)


def get_ep(jduuid: str = ''):
    if not jduuid:
        jduuid = ''.join(str(uuid.uuid4()).split('-'))
    ts = str(int(time.time() * 1000))
    bsjduuid = base64Encode(jduuid)
    area = base64Encode('%s_%s_%s_%s' % (
        random.randint(1, 10000), random.randint(1, 10000), random.randint(1, 10000), random.randint(1, 10000)))
    d_model = random.choice(['Mi11Ultra', 'Mi11', 'Mi10'])
    d_model = base64Encode(d_model)
    return '{"hdid":"JM9F1ywUPwflvMIpYPok0tt5k9kW4ArJEU3lfLhxBqw=","ts":%s,"ridx":-1,"cipher":{"area":"%s","d_model":"%s","wifiBssid":"dW5hbw93bq==","osVersion":"CJS=","d_brand":"WQvrb21f","screen":"CtS1DIenCNqm","uuid":"%s","aid":"%s","openudid":"%s"},"ciphertype":5,"version":"1.2.0","appname":"com.jingdong.app.mall"}' % (
        int(ts) - random.randint(100, 1000), area, d_model, bsjduuid, bsjduuid, bsjduuid), jduuid, ts


def get_sign(functionId, body, client: str = "android", clientVersion: str = '11.2.8', jduuid: str = ''):
    if isinstance(body, dict):
        d = body
        body = json.dumps(body)
    else:
        d = json.loads(body)
    if "eid" in d:
        eid = d["eid"]
    else:
        eid = randomeid()
    ep, suid, st = get_ep(jduuid)
    sv = random.choice(["102", "111", "120"])
    all_arg = "functionId=%s&body=%s&uuid=%s&client=%s&clientVersion=%s&st=%s&sv=%s" % (
        functionId, body, suid, client, clientVersion, st, sv)
    back_bytes = sign_core(str.encode(all_arg))
    sign = hashlib.md5(base64.b64encode(back_bytes)).hexdigest()
    convertUrl = 'body=%s&clientVersion=%s&client=%s&sdkVersion=31&lang=zh_CN&harmonyOs=0&networkType=wifi&oaid=%s&ef=1&ep=%s&st=%s&sign=%s&sv=%s' % (
        body, clientVersion, client, suid, urllib.parse.quote(ep), st, sign, sv)
    return convertUrl


def getcookie_wskey(key):
    proxys = proxy_url
    if os.environ.get("DY_PROXY") is not None:
        proxys = get_proxy_api(proxy_url)
    body = "body=%7B%22to%22%3A%22https%3A//plogin.m.jd.com/jd-mlogin/static/html/appjmp_blank.html%22%7D"
    pin_matches = re.findall(r'pin=([^; ]+)', key)
    pin = pin_matches[0] if pin_matches else "unknown"
    token = "xxx"
    for num in range(0, 5):
        proxies_dict = {"http": proxys, "https": proxys} if proxys else None
        try:
            sign = get_sign("genToken", {"url": "https://plogin.m.jd.com/jd-mlogin/static/html/appjmp_blank.html"},
                            "android", "11.2.8")
            if not sign:
                printf(f"【警告】{unquote(pin)}第{num + 1}次获取sign失败，重试")
                continue
            url = f"http://api.m.jd.com/client.action?functionId=genToken&{sign}"
            headers = {
                "cookie": key,
                'user-agent': UserAgent,
                'accept-language': 'zh-Hans-CN;q=1, en-CN;q=0.9',
                'content-type': 'application/x-www-form-urlencoded;'
            }
            resp = post(url=url, headers=headers, data=body, verify=False, proxies=proxies_dict, timeout=15)
            try:
                token_json = resp.json()
            except Exception:
                printf(f"【错误】{unquote(pin)}第{num + 1}次返回不是JSON：{resp.text}")
                token_json = {}
            token = token_json.get('tokenKey', 'xxx')
        except Exception as error:
            printf(f"【警告】{unquote(pin)}第{num + 1}次请求token异常，5秒后重试：{error}")
            token = "xxx"
        if token != "xxx":
            break
        else:
            printf(f"【警告】{unquote(pin)}第{num + 1}次获取token失败，5秒后重试")
            time.sleep(5)
            randomuserAgent()
            if os.environ.get("DY_PROXY") is not None:
                proxys = get_proxy_api(proxy_url)
    if token == "xxx":
        printf(f"【错误】{unquote(pin)}多次获取token失败，跳过此wskey")
        return "Error"
    for num in range(0, 5):
        proxies_dict = {"http": proxys, "https": proxys} if proxys else None
        url = 'https://un.m.jd.com/cgi-bin/app/appjmp'
        params = {
            'tokenKey': token,
            'to': 'https://plogin.m.jd.com/cgi-bin/m/thirdapp_auth_page',
            'client_type': 'android',
            'appid': 879,
            'appup_type': 1,
        }
        try:
            res = get(url=url, params=params, verify=False,
                      allow_redirects=False, proxies=proxies_dict, timeout=15).cookies.get_dict()
        except Exception as error:
            printf(f"【警告】{unquote(pin)}在获取cookie时失败，等待5秒后重试")
            time.sleep(5)
            if num == 4:
                printf(f"【错误】{unquote(pin)}在获取cookie时：\n{error}")
                return "Error"
            randomuserAgent()
            if os.environ.get("DY_PROXY") is not None:
                proxys = get_proxy_api(proxy_url)
            continue
        try:
            if "app_open" in res.get('pt_key', ''):
                cookie = f"pt_key={res['pt_key']};pt_pin={res['pt_pin']};"
                return cookie
            else:
                return "Error:" + str(res)
        except Exception as error:
            printf(f"【错误】{unquote(pin)}在获取cookie时：\n{str(res)}")
            return "Error"
    return "Error"


def arcadia_getwskey():
    possible_paths = ['/arcadia/config/account.json', '/jd/config/account.json']
    for wskey_file in possible_paths:
        if os.path.isfile(wskey_file):
            with open(wskey_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            json_data = []
            for item in data:
                if not item.get('pt_pin') or not item.get('ws_key'):
                    continue
                pt_pin = item['pt_pin']
                ws_key = item['ws_key']
                remarks = item['remarks'][0] if item.get('remarks') else ''
                json_item = f"pin={pt_pin};wskey={ws_key};"
                json_data.append((json_item, remarks))
            return json_data
    return []


def arcadia_subcookie(cookie, token):
    url = 'http://127.0.0.1:5678/openApi/updateCookie'
    headers = {'Content-Type': 'application/json', 'Authorization': 'Bearer ', 'api-token': f'{token}'}
    data = {
        "cookie": cookie
    }
    res = post(url, data=json.dumps(data), headers=headers, timeout=15).json()
    return res


def _is_same_pin(env_value, target_pin):
    """精确判断环境变量中的 pt_pin 是否与目标 pin 一致"""
    match = re.search(r'pt_pin=([^;]+)', env_value or '')
    if not match:
        return False
    env_pin = match.group(1)
    return env_pin == target_pin or unquote(env_pin) == unquote(target_pin)


def subcookie(pt_pin, cookie, token):
    remark = ""
    if token != "":
        strptpin = unquote(pt_pin, 'utf-8') if '%' in pt_pin else pt_pin
        url = f'{ql_url}{api_base}/envs'
        headers = {'Authorization': f'Bearer {token}'}
        params = {'searchValue': pt_pin}
        try:
            datas = get(url, params=params, headers=headers, timeout=15).json().get('data', [])
        except Exception as e:
            printf(f"【错误】获取envs失败: {e}")
            return
        old = False
        env_id = None
        is_mongo_id = False
        for data in datas:
            val = data.get('value', '')
            if data.get('name') == 'JD_COOKIE' and "pt_key" in val and _is_same_pin(val, pt_pin):
                if '_id' in data:
                    env_id = data['_id']
                    is_mongo_id = True
                else:
                    env_id = data['id']
                    is_mongo_id = False
                old = True
                remark = data.get('remarks') or ""
                if remark:
                    strptpin = strptpin + "(" + remark.split("@@")[0] + ")"
                break
        if old:
            if is_mongo_id:
                body = {"name": "JD_COOKIE", "value": cookie, "_id": env_id}
            else:
                body = {"name": "JD_COOKIE", "value": cookie, "id": env_id}
            if remark:
                body["remarks"] = remark
            put(url, json=body, headers=headers, timeout=15)
            enable_url = f'{ql_url}{api_base}/envs/enable'
            put(enable_url, json=[env_id], headers=headers, timeout=15)
            printf(f"更新成功：{strptpin}")
        else:
            body = [{"value": cookie, "name": "JD_COOKIE"}]
            post(url, json=body, headers=headers, timeout=15)
            printf(f"新增成功：{strptpin}")


def getRemark(pt_pin, token):
    remark = ""
    strreturn = unquote(pt_pin, 'utf-8') if '%' in pt_pin else pt_pin
    if token != "":
        url = f'{ql_url}{api_base}/envs'
        headers = {'Authorization': f'Bearer {token}'}
        params = {'searchValue': pt_pin}
        try:
            datas = get(url, params=params, headers=headers, timeout=15).json().get('data', [])
        except Exception:
            datas = []
        for data in datas:
            val = data.get('value', '')
            if data.get('name') == 'JD_COOKIE' and "pt_key" in val and _is_same_pin(val, pt_pin):
                remark = data.get('remarks') or ""
                break
        if remark:
            strreturn = strreturn + "(" + remark.split("@@")[0] + ")"
    return strreturn


def get_latest_file(files):
    latest_file = None
    latest_mtime = 0
    for file in files:
        try:
            stats = os.stat(file)
            mtime = stats.st_mtime
            if mtime > latest_mtime:
                latest_mtime = mtime
                latest_file = file
        except FileNotFoundError:
            continue
    return latest_file


def read_ql_token(config_path):
    """从青龙 keyv.sqlite 或 auth.json 中安全读取 token"""
    if not config_path:
        return ""
    try:
        if 'keyv' in config_path:
            with open(config_path, "r", encoding="latin1") as file:
                auth = file.read()
                matches = re.search(r'"token":"([^"]*)"(?!.*"token":)', auth)
                return matches.group(1) if matches else ""
        else:
            with open(config_path, "r", encoding="utf-8") as file:
                auth = json.load(file)
                return auth.get("token", "")
    except Exception as e:
        printf(f"读取本地Token文件失败({config_path}): {e}")
        return ""


def get_openapi_token():
    """通过青龙 OpenAPI 获取 token"""
    client_id = os.environ.get("QL_CLIENT_ID")
    client_secret = os.environ.get("QL_CLIENT_SECRET")
    if not client_id or not client_secret:
        return ""
    auth_url = f"{ql_url}/open/auth/token"
    try:
        resp = get(auth_url, params={"client_id": client_id, "client_secret": client_secret}, timeout=15).json()
        return resp.get("data", {}).get("token", "")
    except Exception as e:
        printf(f"OpenAPI 获取Token失败: {e}")
        return ""


def main():
    printf("版本: 20230602 (已适配新版青龙5700端口)")
    printf("说明: 如果用Wxpusher通知需配置WP_APP_TOKEN_ONE和WP_APP_MAIN_UID，其中WP_APP_MAIN_UID是你的Wxpusher UID")
    printf("隧道型代理池接口:export WSKEY_PROXY_TUNNRL='http://127.0.0.1:123456'")
    printf("拉取型代理API接口(数据格式:txt;提取数量:每次一个):export DY_PROXY='http://xxx.com/apiUrl'")
    printf("没有代理可以自行注册，比如携趣，巨量，每日免费1000IP，完全够用")
    printf("====================================")
    global proxy_url, api_base, ql_url
    proxy_url = os.environ.get("DY_PROXY") or os.environ.get("WSKEY_PROXY_TUNNRL") or None
    iswxpusher = False

    token_file_list = ['/ql/data/db/keyv.sqlite', '/ql/data/config/auth.json', '/ql/config/auth.json']
    config = get_latest_file(token_file_list)
    envtype = "ql"
    if os.path.exists("/arcadia/config/auth.json"):
        config = "/arcadia/config/auth.json"
        envtype = "arcadia"
    if not config and not os.environ.get("QL_CLIENT_ID"):
        printf("无法判断使用环境（未找到认证文件且未配置QL_CLIENT_ID），退出脚本!")
        return

    try:
        if not os.environ.get("WP_APP_TOKEN_ONE") or not os.environ.get("WP_APP_MAIN_UID"):
            printf('没有配置Wxpusher相关变量,将调用sendNotify.py发送通知')
        else:
            printf('检测到已配置Wxpusher相关变量,将使用Wxpusher发送通知')
            iswxpusher = True
    except Exception:
        iswxpusher = False

    if proxy_url is None:
        printf("没有配置代理，无法使用代理!\n请配置环境变量WSKEY_PROXY_TUNNRL或DY_PROXY\n")
        printf("====================================")
    else:
        printf(f"已配置代理: {proxy_url}\n")

    resurt = ""
    resurt1 = ""
    resurt2 = ""
    summary = ""
    datas = []
    token = ""
    headers = {}

    if envtype == "ql":
        ql_url = detect_ql_base_url()
        token = read_ql_token(config)
        body = {'searchValue': 'JD_WSCK'}
        req_res = None

        if token:
            api_base = "/api"
            url = f'{ql_url}{api_base}/envs'
            headers = {'Authorization': f'Bearer {token}'}
            try:
                req_res = get(url, params=body, headers=headers, timeout=15)
            except Exception as e:
                printf(f"请求青龙接口异常({url}): {e}")
                return

        need_openapi = (
            not token
            or req_res is None
            or req_res.status_code == 401
            or (req_res.status_code == 200 and req_res.json().get('code') == 401)
        )

        if need_openapi:
            if os.environ.get("QL_CLIENT_ID") and os.environ.get("QL_CLIENT_SECRET"):
                printf("本地Token不可用或已失效(401)，正在无缝切换OpenAPI...")
                api_base = "/open"
                token = get_openapi_token()
                if not token:
                    printf("OpenAPI Token 获取失败，请检查 QL_CLIENT_ID 和 QL_CLIENT_SECRET 配置!")
                    return
                headers = {'Authorization': f'Bearer {token}'}
                url = f'{ql_url}{api_base}/envs'
                try:
                    req_res = get(url, params=body, headers=headers, timeout=15)
                except Exception as e:
                    printf(f"请求青龙OpenAPI接口异常({url}): {e}")
                    return
            else:
                printf("本地Token失效或未获取到(401)，请登录一次青龙面板，或在环境变量中配置 QL_CLIENT_ID 和 QL_CLIENT_SECRET。")
                return

        try:
            datas = req_res.json().get('data', [])
        except Exception as e:
            printf(f"获取JD_WSCK失败: {e}，返回内容: {req_res.text if req_res else ''}")
            datas = []

    elif envtype == "arcadia":
        with open(config, "r", encoding="utf-8") as f1:
            data = json.load(f1)
            token = data.get('openApiToken', '')
        url = 'http://127.0.0.1:5678/openApi/count'
        headers = {'Content-Type': 'application/json', 'Authorization': 'Bearer ', 'api-token': f'{token}'}
        try:
            datas = get(url, headers=headers, timeout=15).json()["data"]["accountCount"]
        except Exception as e:
            printf(f"获取Arcadia账号数量失败: {e}")
            datas = 0

    if (isinstance(datas, int) and datas > 0) or (isinstance(datas, list) and len(datas) > 0):
        printf("\n===============开始转换JD_WSCK==============")
    else:
        printf("\n错误:没有需要转换的JD_WSCK，退出脚本!")
        return

    if envtype in ('ql', ''):
        for data in datas:
            randomuserAgent()
            if data.get('status', 0) != 0:
                continue
            key = data.get('value', '')
            pin_matches = re.findall(r'(pin=([^; ]+)(?=;?))', key)
            if not pin_matches:
                printf(f"跳过格式异常的JD_WSCK: {key}")
                continue
            pin = pin_matches[0][1]
            cookie = getcookie_wskey(key)
            if cookie and isinstance(cookie, str) and "app_open" in cookie:
                orgpin = cookie.split(";")[1].split("=")[1]
                subcookie(orgpin, cookie, token)
                newpin = getRemark(orgpin, token)
                resurt1 = resurt1 + f"转换成功：{newpin}\n"
            else:
                newpin = getRemark(pin, token)
                if isinstance(cookie, str) and "fake_" in cookie:
                    message = f"{newpin}的wskey过期了！"
                    printf(message)
                    disable_url = f'{ql_url}{api_base}/envs/disable'
                    env_id = data['_id'] if '_id' in data else data['id']
                    put(disable_url, json=[env_id], headers=headers, timeout=15)
                    printf(f"禁用成功:{newpin}")
                    resurt2 = resurt2 + f"wskey已禁用:{newpin}\n"
                else:
                    message = f"转换失败:{newpin}"
                    resurt2 = resurt2 + f"转换失败:{newpin}\n"

    elif envtype == "arcadia":
        wslist = arcadia_getwskey()
        for ws, remark in wslist:
            randomuserAgent()
            pin_matches = re.findall(r'(pin=([^; ]+)(?=;?))', ws)
            if not pin_matches:
                continue
            pin = pin_matches[0][1]
            printf(f"当前转换的pin:\n{pin}")
            cookie = getcookie_wskey(ws)
            printf(f"转换后的cookie:\n{cookie}\n")
            if cookie and isinstance(cookie, str) and "app_open" in cookie:
                res = arcadia_subcookie(cookie, token)
                resurt1 = resurt1 + f"转换成功：{remark}@{pin}"
                if res.get("code") == 1:
                    resurt1 = resurt1 + "，面板同步成功！ ✅\n"
                else:
                    resurt1 = resurt1 + "，面板同步失败，token错误或者请求失败。 ❌\n"
            else:
                if isinstance(cookie, str) and "fake_" in cookie:
                    message = f"{remark}@{pin}，wskey可能过期了！ ❌\n"
                    printf(message)
                    resurt2 = resurt2 + f"{remark}@{pin}，wskey可能过期了！ ❌\n"
                else:
                    message = f"{remark}@{pin}，转换失败！ ❌"
                    printf(message)
                    resurt2 = resurt2 + f"{remark}@{pin}，转换失败！ ❌\n"

    if resurt2 != "":
        resurt = "👇👇👇👇👇转换异常👇👇👇👇👇\n" + resurt2 + "\n"
        summary = "部分CK转换异常"
        if resurt1 != "":
            resurt = resurt + "👇👇👇👇👇转换成功👇👇👇👇👇\n" + resurt1
        if iswxpusher:
            send_notification("JD_WSCK转换结果", resurt, summary)
        else:
            if hadsend:
                send("JD_WSCK转换结果", resurt)
            else:
                printf("没有启用通知!")
    else:
        if resurt1 != "":
            resurt = resurt + "👇👇👇👇👇转换成功👇👇👇👇👇\n" + resurt1
            summary = "全部转换成功"
        if iswxpusher:
            send_notification("JD_WSCK转换结果", resurt, summary)
        else:
            if hadsend:
                send("JD_WSCK转换结果", resurt)
            else:
                printf("没有启用通知!")

    printf("\n\n===============转换结果==============\n")
    printf(resurt)


if __name__ == '__main__':
    main()
