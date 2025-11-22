import os
import time
import subprocess
from pyngrok import ngrok

API_PORT = 8000
NGROK_AUTH_TOKEN = "2gUJ3BXLM8I86CjaYpwGVJNllL2_CyLD7cDzRjgwepyd6JVT"
LLAMA_DIR = "/home/jovyan/llama/LLaMA-Factory"

ngrok.set_auth_token(NGROK_AUTH_TOKEN)

# 檢查 Python 虛擬環境是否啟動
if not os.environ.get("VIRTUAL_ENV"):
    print("⚠️  未啟動 Python 虛擬環境！請使用 `source venv/bin/activate` 啟動。")
    exit(1)

# 設定環境變數
os.environ["API_PORT"] = str(API_PORT)

# 檢查 API 端口是否被占用
def is_port_in_use(port):
    try:
        result = subprocess.run(["lsof", "-i", f":{port}"], capture_output=True, text=True)
        return bool(result.stdout.strip())  # 如果有輸出，代表端口被占用
    except FileNotFoundError:
        print("⚠️  `lsof` 命令未找到，無法檢查端口是否被占用。")
        return False

if is_port_in_use(API_PORT):
    print(f"⚠️  端口 {API_PORT} 已經被占用，請嘗試更換端口或關閉其他服務。")
    exit(1)

# 啟動 LlamaFactory API
llama_cmd = f"""
/bin/bash -c 'source /opt/conda/etc/profile.d/conda.sh && \
conda activate llama_factory && \
CUDA_VISIBLE_DEVICES=0 API_PORT={API_PORT} llamafactory-cli api \
    --model_name_or_path meta-llama/Llama-3.2-3B-Instruct \
    --adapter_name_or_path {LLAMA_DIR}/saves/Llama-3.2-3B-Instruct/lora/train_2025-02-18-08-23-01 \
    --template llama3 \
    --finetuning_type lora'
"""

print("🔹 啟動 LlamaFactory API...")
llama_process = subprocess.Popen(llama_cmd, shell=True, executable="/bin/bash", env=os.environ)

# **等待 API 啟動（最多 5 分鐘）**
print("🔹 等待 API 啟動...")
max_wait_time = 300  # 最多等 300 秒 (5 分鐘)
elapsed_time = 0

def is_api_running():
    try:
        response = subprocess.run(["curl", "-s", f"http://localhost:{API_PORT}/docs"], capture_output=True, text=True)
        return "Swagger UI" in response.stdout
    except Exception:
        return False

while elapsed_time < max_wait_time:
    if is_api_running():
        print("✅ API 啟動成功！")
        break
    time.sleep(5)
    elapsed_time += 5
else:
    print("❌ API 沒有成功啟動！請檢查 LlamaFactory 是否正常執行。")
    llama_process.terminate()
    exit(1)

# **啟動 ngrok**
print("🔹 啟動 ngrok 隧道...")
try:
    public_url = ngrok.connect(API_PORT, "http").public_url
    os.environ["API_BASE_URL"] = public_url
    print(f"✅ 你的 API 可從這裡存取: {public_url}")
except Exception as e:
    print(f"❌ 無法啟動 ngrok: {e}")
    llama_process.terminate()
    exit(1)

# **保持進程運行**
try:
    while True:
        time.sleep(60)
except KeyboardInterrupt:
    print("\n🔻 停止 API 服務與 ngrok")
    llama_process.terminate()
    ngrok.kill()
