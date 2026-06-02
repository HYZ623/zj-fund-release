from flask import Flask, render_template_string, request, jsonify
from flask_cors import CORS
import requests
import json
import os
import logging
from logging.handlers import RotatingFileHandler

# 初始化Flask应用
app = Flask(__name__)
# 启用跨域支持，允许外网访问
CORS(app)

# 配置日志
LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'LOG')
os.makedirs(LOG_DIR, exist_ok=True)

# 创建日志文件处理器（每天一个日志文件，最大10MB，保留30天）
log_file = os.path.join(LOG_DIR, 'app.log')
handler = RotatingFileHandler(
    log_file,
    maxBytes=10*1024*1024,  # 10MB
    backupCount=30,
    encoding='utf-8'
)
handler.setFormatter(logging.Formatter(
    '%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
))

# 配置应用日志
app.logger.setLevel(logging.INFO)
app.logger.addHandler(handler)

# 同时输出到控制台
console_handler = logging.StreamHandler()
console_handler.setFormatter(logging.Formatter(
    '%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
))
app.logger.addHandler(console_handler)

# 固定Basic Auth认证信息
FIXED_BASIC_AUTH_USERNAME = "ysct01"
FIXED_BASIC_AUTH_PASSWORD = "prod@ysct##"

# 前端页面模板（）
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>资金/预算释放接口</title>
    <style>
        :root {
            --bg-start: #f7f9fc;
            --bg-end: #eef3f9;
            --card-bg: #ffffff;
            --text-primary: #0f172a;
            --text-secondary: #64748b;
            --line: #e2e8f0;
            --line-focus: #2563eb;
            --shadow: 0 16px 40px rgba(15, 23, 42, 0.08);
            --primary: #2563eb;
            --primary-hover: #1d4ed8;
            --success: #16a34a;
            --success-hover: #15803d;
            --danger-bg: #fff1f2;
            --danger-line: #fecdd3;
            --danger-text: #be123c;
            --ok-bg: #ecfdf3;
            --ok-line: #bbf7d0;
            --ok-text: #166534;
        }
        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }
        body {
            font-family: "Microsoft YaHei", "PingFang SC", Arial, sans-serif;
            min-height: 100vh;
            margin: 0;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 28px 16px;
            background: linear-gradient(145deg, var(--bg-start) 0%, var(--bg-end) 100%);
            color: var(--text-primary);
        }
        .container {
            width: min(720px, 100%);
            background: var(--card-bg);
            padding: 32px 28px;
            border-radius: 16px;
            border: 1px solid rgba(148, 163, 184, 0.2);
            box-shadow: var(--shadow);
        }
        .page-title {
            font-size: 24px;
            font-weight: 700;
            line-height: 1.2;
            margin-bottom: 8px;
            letter-spacing: 0.2px;
        }
        .page-subtitle {
            color: var(--text-secondary);
            font-size: 13px;
            margin-bottom: 24px;
        }
        .form-group {
            margin-bottom: 18px;
        }
        label {
            display: block;
            margin-bottom: 8px;
            font-weight: 600;
            color: #1e293b;
            font-size: 13px;
            letter-spacing: 0.2px;
        }
        input, select {
            width: 100%;
            padding: 11px 12px;
            border: 1px solid var(--line);
            border-radius: 10px;
            font-size: 14px;
            color: var(--text-primary);
            outline: none;
            background: #fff;
            transition: all 0.2s ease;
        }
        input:focus, select:focus {
            border-color: var(--line-focus);
            box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.14);
        }
        input::placeholder {
            color: #94a3b8;
        }
        .btn-group {
            display: flex;
            gap: 12px;
            margin-top: 8px;
            margin-bottom: 16px;
        }
        .btn-submit {
            flex: 1;
            padding: 12px;
            border: none;
            border-radius: 10px;
            font-size: 14px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s ease;
            color: white;
            letter-spacing: 0.2px;
        }
        .btn-fund-release {
            background: var(--primary);
        }
        .btn-budget-release {
            background: var(--success);
        }
        .btn-fund-release:hover {
            background: var(--primary-hover);
        }
        .btn-budget-release:hover {
            background: var(--success-hover);
        }
        .btn-submit:disabled {
            opacity: 0.65;
            cursor: not-allowed;
        }
        .loading {
            margin-top: 6px;
            display: none;
            color: #1d4ed8;
            font-size: 13px;
            line-height: 1.5;
            padding: 10px 12px;
            border-radius: 10px;
            background: #eff6ff;
            border: 1px solid #bfdbfe;
        }
        .result-area {
            margin-top: 16px;
            padding: 14px;
            border: 1px solid var(--line);
            border-radius: 12px;
            background: #f8fafc;
            display: none;
        }
        .result-title {
            font-weight: 600;
            margin-bottom: 8px;
            color: #1e293b;
            font-size: 13px;
        }
        .result-content {
            font-family: "Consolas", monospace;
            font-size: 13px;
            line-height: 1.6;
            color: #0f172a;
            white-space: pre-wrap;
            overflow-wrap: anywhere;
            max-height: 360px;
            overflow: auto;
        }
        .result-success {
            background: var(--ok-bg);
            border-color: var(--ok-line);
        }
        .result-success .result-title {
            color: var(--ok-text);
        }
        .result-error {
            background: var(--danger-bg);
            border-color: var(--danger-line);
        }
        .result-error .result-title {
            color: var(--danger-text);
        }
        @media (max-width: 640px) {
            .container {
                padding: 24px 16px;
                border-radius: 14px;
            }
            .btn-group {
                flex-direction: column;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <h1 class="page-title">资金/预算释放</h1>
        <p class="page-subtitle">输入单据号并选择系统后，一键执行释放操作</p>

        <div class="form-group">
            <label for="documentNumber">单据号</label>
            <input type="text" id="documentNumber" placeholder="请输入单据号（如CGXQ-2512240006）">
        </div>
        <div class="form-group">
            <label for="platform">系统名称</label>
            <select id="platform">
                <option value="">请选择系统</option>
                <option value="REIMBURSEMENT_SYSTEM">报账系统</option>
                <option value="CONTRACT_SYSTEM">合同系统</option>
            </select>
        </div>

        <div class="btn-group">
            <button class="btn-submit btn-fund-release" onclick="submitRequest('fund')">释放资金占用</button>
            <button class="btn-submit btn-budget-release" onclick="submitRequest('budget')">释放预算占用</button>
        </div>

        <div class="loading" id="loading">正在调用接口，请稍候...</div>

        <div class="result-area" id="resultArea">
            <div class="result-title" id="resultTitle">接口返回结果</div>
            <div class="result-content" id="resultContent"></div>
        </div>
    </div>

    <script>
        /**
         * 将接口错误信息解析为一句可读文本
         * @param {any} errorData
         * @returns {string}
         */
        function parseErrorToSentence(errorData) {
            if (!errorData) {
                return '未知错误，请稍后重试';
            }

            // 后端常见字段优先
            if (typeof errorData === 'object') {
                const candidates = [
                    errorData.message,
                    errorData.error,
                    errorData.msg,
                    errorData.detail,
                    errorData.response_text
                ];
                for (const item of candidates) {
                    if (item && String(item).trim()) {
                        return String(item).trim();
                    }
                }
                try {
                    return JSON.stringify(errorData);
                } catch (_) {
                    return '接口返回异常信息，无法解析';
                }
            }

            // 字符串场景：尝试当作JSON解析
            if (typeof errorData === 'string') {
                const raw = errorData.trim();
                if (!raw) {
                    return '未知错误，请稍后重试';
                }
                try {
                    const parsed = JSON.parse(raw);
                    return parseErrorToSentence(parsed);
                } catch (_) {
                    return raw;
                }
            }

            return String(errorData);
        }

        /**
         * 提交请求核心函数
         * @param {string} type - 接口类型：'fund'（资金释放）、'budget'（预算释放）
         */
        function submitRequest(type) {
            // 1. 获取并校验公共输入参数
            const documentNumber = document.getElementById('documentNumber').value.trim();
            const platform = document.getElementById('platform').value.trim();
            const loading = document.getElementById('loading');
            const resultArea = document.getElementById('resultArea');
            const resultTitle = document.getElementById('resultTitle');
            const resultContent = document.getElementById('resultContent');
            const buttons = document.querySelectorAll('.btn-submit');

            if (!documentNumber) {
                alert('请输入单据号！');
                return;
            }
            if (!platform) {
                alert('请选择系统名称！');
                return;
            }

            // 2. 显示加载状态，重置结果区域
            loading.style.display = 'block';
            buttons.forEach(btn => btn.disabled = true);
            resultArea.style.display = 'none';
            resultArea.className = 'result-area';
            resultContent.textContent = '';

            // 3. 确定目标接口路径
            const apiPath = type === 'fund' ? '/call_fund_api' : '/call_budget_api';
            // 4. 更新结果标题，明确当前操作
            resultTitle.textContent = type === 'fund' 
                ? '资金释放接口返回结果' 
                : '预算释放接口返回结果';

            // 5. 发送AJAX请求到后端
            fetch(apiPath, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    documentNumber: documentNumber,
                    platform: platform
                })
            })
            .then(response => {
                // 处理HTTP响应状态（非200也返回JSON格式）
                if (!response.ok) {
                    return response.json().then(err => Promise.reject(err));
                }
                return response.json();
            })
            .then(data => {
                // 成功：显示原始返回数据
                loading.style.display = 'none';
                buttons.forEach(btn => btn.disabled = false);
                resultArea.style.display = 'block';
                resultArea.classList.add('result-success');
                resultContent.textContent = JSON.stringify(data, null, 2);
            })
            .catch(error => {
                // 失败：显示原始错误信息
                loading.style.display = 'none';
                buttons.forEach(btn => btn.disabled = false);
                resultArea.style.display = 'block';
                resultArea.classList.add('result-error');
                resultContent.textContent = JSON.stringify(error, null, 2);
            });
        }

        // 回车直接触发资金释放，提高操作效率
        document.getElementById('documentNumber').addEventListener('keydown', function(event) {
            if (event.key === 'Enter') {
                submitRequest('fund');
            }
        });
    </script>
</body>
</html>
"""


# ---------------------- 后端路由：区分两个接口 ----------------------
@app.route('/')
def index():
    """首页：展示包含两个按钮的前端页面"""
    return render_template_string(HTML_TEMPLATE)


@app.route('/call_fund_api', methods=['POST'])
def call_fund_api():
    try:
        # 获取前端参数
        request_data = request.get_json()
        document_number = request_data.get('documentNumber')
        platform = request_data.get('platform')

        # 记录请求日志
        app.logger.info(f'[资金释放] 收到请求 - 单据号: {document_number}, 系统: {platform}')

        # 原有目标接口地址
        target_url = 'https://ysmart.ysservice.com.cn/ysmart/fund/thirdparty/newFundingRelease'
        # 构造请求参数（与原有逻辑一致）
        api_params = {
            "documentNumber": document_number,
            "platform": platform
        }

        response = requests.post(
            url=target_url,
            json=api_params,
            auth=(FIXED_BASIC_AUTH_USERNAME, FIXED_BASIC_AUTH_PASSWORD),
            timeout=30
        )

        if response.status_code == 200:
            result = response.json()
            # 记录成功日志
            app.logger.info(f'[资金释放] 请求成功 - 单据号: {document_number}, 响应: {json.dumps(result, ensure_ascii=False)}')
            return jsonify(result)
        else:
            # 记录失败日志
            app.logger.error(f'[资金释放] 请求失败 - 单据号: {document_number}, 状态码: {response.status_code}, 响应: {response.text}')
            return jsonify({
                "status_code": response.status_code,
                "error": "资金释放接口返回非200状态码",
                "response_text": response.text
            }), 400  # 后端返回400状态码，前端捕获为错误

    except Exception as e:
        # 记录异常日志
        app.logger.error(f'[资金释放] 发生异常 - 单据号: {document_number}, 错误: {str(e)}')
        return jsonify({
            "error": "调用资金释放接口时发生异常",
            "message": str(e)
        }), 500  # 服务器异常返回500


@app.route('/call_budget_api', methods=['POST'])
def call_budget_api():
    """新增预算释放接口：调用你提供的 releaseJdOnly"""
    try:
        # 获取前端参数（与资金接口共用参数结构）
        request_data = request.get_json()
        document_number = request_data.get('documentNumber')
        platform = request_data.get('platform')

        # 记录请求日志
        app.logger.info(f'[预算释放] 收到请求 - 单据号: {document_number}, 系统: {platform}')

        # 你提供的预算释放目标接口地址
        target_url = 'https://ysmart.ysservice.com.cn/ysmart/fund/thirdparty/releaseJdOnly'
        # 构造请求参数（默认与资金接口一致，若有差异可在此调整）
        api_params = {
            "documentNumber": document_number,
            "platform": platform
        }

        response = requests.post(
            url=target_url,
            json=api_params,
            auth=(FIXED_BASIC_AUTH_USERNAME, FIXED_BASIC_AUTH_PASSWORD),
            timeout=30
        )

        if response.status_code == 200:
            result = response.json()
            # 记录成功日志
            app.logger.info(f'[预算释放] 请求成功 - 单据号: {document_number}, 响应: {json.dumps(result, ensure_ascii=False)}')
            return jsonify(result)
        else:
            # 记录失败日志
            app.logger.error(f'[预算释放] 请求失败 - 单据号: {document_number}, 状态码: {response.status_code}, 响应: {response.text}')
            return jsonify({
                "status_code": response.status_code,
                "error": "预算释放接口返回非200状态码",
                "response_text": response.text
            }), 400

    except Exception as e:
        # 记录异常日志
        app.logger.error(f'[预算释放] 发生异常 - 单据号: {document_number}, 错误: {str(e)}')
        return jsonify({
            "error": "调用预算释放接口时发生异常",
            "message": str(e)
        }), 500


# 启动应用
if __name__ == '__main__':
    import socket

    def find_available_port(start_port=5000, max_ports=100):
        """查找从start_port开始的第一个可用端口"""
        for port in range(start_port, start_port + max_ports):
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                if s.connect_ex(('localhost', port)) != 0:
                    return port
        raise Exception(f"从{start_port}到{start_port + max_ports - 1}的端口均被占用")

    # 获取可用端口（Railway会通过环境变量PORT指定）
    port = int(os.environ.get('PORT', find_available_port(start_port=5000)))

    print(f"\n{'='*50}")
    print(f"服务已启动！")
    print(f"本地访问：http://127.0.0.1:{port}")
    print(f"局域网访问：http://<你的IP>:{port}")
    print(f"{'='*50}\n")

    app.run(host='0.0.0.0', port=port, debug=False)