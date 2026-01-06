#!/usr/bin/env python3
"""
乡策云脑教学平台 - 后端API代理服务器
用于代理前端的AI API请求到硅基流动
支持动态配置API接口、密钥和模型
"""

from flask import Flask, request, jsonify, send_from_directory, make_response
import requests
import os
import json

app = Flask(__name__, static_folder='.', static_url_path='')

# 默认API配置
DEFAULT_CONFIG = {
    "api_url": "https://api.siliconflow.cn/v1/chat/completions",
    "api_key": "sk-vcmfzmbdkskkdkvmywqryfscdoitatpdrlygqwaljlyiveng",
    "model": "Qwen/Qwen2.5-7B-Instruct",
    "available_models": [
        {"id": "Qwen/Qwen2.5-7B-Instruct", "name": "Qwen2.5-7B (推荐，速度快)"},
        {"id": "Qwen/Qwen2.5-14B-Instruct", "name": "Qwen2.5-14B (更强，较慢)"},
        {"id": "deepseek-ai/DeepSeek-V3", "name": "DeepSeek-V3 (最强，最慢)"},
        {"id": "deepseek-ai/DeepSeek-R1-Distill-Qwen-7B", "name": "DeepSeek-R1-7B (推理增强)"}
    ]
}

# 当前配置（可动态修改）
current_config = DEFAULT_CONFIG.copy()

# 配置文件路径
CONFIG_FILE = os.path.join(os.path.dirname(__file__), 'api_config.json')

def load_config():
    """从文件加载配置"""
    global current_config
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                saved_config = json.load(f)
                current_config.update(saved_config)
    except Exception as e:
        print(f"加载配置失败: {e}")

def save_config():
    """保存配置到文件"""
    try:
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump({
                "api_url": current_config["api_url"],
                "api_key": current_config["api_key"],
                "model": current_config["model"]
            }, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"保存配置失败: {e}")

# 启动时加载配置
load_config()

def add_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    return response

@app.after_request
def after_request(response):
    return add_cors_headers(response)

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/<path:path>')
def static_files(path):
    return send_from_directory('.', path)

@app.route('/api/config', methods=['GET', 'POST', 'OPTIONS'])
def api_config():
    """获取或更新API配置"""
    if request.method == 'OPTIONS':
        return make_response('', 204)
    
    if request.method == 'GET':
        # 返回当前配置（隐藏部分API密钥）
        safe_config = current_config.copy()
        if safe_config["api_key"]:
            key = safe_config["api_key"]
            safe_config["api_key_display"] = key[:8] + "****" + key[-4:] if len(key) > 12 else "****"
        return jsonify(safe_config)
    
    elif request.method == 'POST':
        try:
            data = request.json
            
            # 更新配置
            if 'api_url' in data and data['api_url']:
                current_config['api_url'] = data['api_url']
            if 'api_key' in data and data['api_key']:
                current_config['api_key'] = data['api_key']
            if 'model' in data and data['model']:
                current_config['model'] = data['model']
            
            # 保存配置
            save_config()
            
            return jsonify({'success': True, 'message': '配置已更新'})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 400

@app.route('/api/test', methods=['POST', 'OPTIONS'])
def test_api():
    """测试API连接"""
    if request.method == 'OPTIONS':
        return make_response('', 204)
    
    try:
        headers = {
            'Authorization': f'Bearer {current_config["api_key"]}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            'model': current_config['model'],
            'messages': [{'role': 'user', 'content': '你好，请简短回复测试'}],
            'temperature': 0.7,
            'max_tokens': 50
        }
        
        response = requests.post(current_config['api_url'], headers=headers, json=payload, timeout=30)
        result = response.json()
        
        if 'error' in result:
            return jsonify({'success': False, 'error': result['error']})
        
        return jsonify({'success': True, 'message': 'API连接正常', 'response': result})
    
    except requests.exceptions.Timeout:
        return jsonify({'success': False, 'error': 'API连接超时'}), 504
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/chat', methods=['POST', 'OPTIONS'])
def chat():
    """代理AI聊天请求"""
    if request.method == 'OPTIONS':
        return make_response('', 204)
    
    try:
        data = request.json
        
        headers = {
            'Authorization': f'Bearer {current_config["api_key"]}',
            'Content-Type': 'application/json'
        }
        
        # 使用请求中的模型或默认模型
        model = data.get('model', current_config['model'])
        
        payload = {
            'model': model,
            'messages': data.get('messages', []),
            'temperature': data.get('temperature', 0.7),
            'max_tokens': data.get('max_tokens', 1024)
        }
        
        response = requests.post(current_config['api_url'], headers=headers, json=payload, timeout=60)
        result = response.json()
        
        return jsonify(result)
    
    except requests.exceptions.Timeout:
        return jsonify({'error': 'AI服务响应超时，请稍后重试'}), 504
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("启动乡策云脑教学平台服务器...")
    print("访问地址: http://localhost:8080")
    print(f"当前API: {current_config['api_url']}")
    print(f"当前模型: {current_config['model']}")
    app.run(host='0.0.0.0', port=8080, debug=False, threaded=True)
