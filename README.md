# TTS 组件

## 1. 项目简介

本组件为通用 TTS 封装，提供统一的 C++ 接口与 Python 绑定，支持本地多种合成引擎，便于集成到 AI Agent 等应用中。当前已支持 Matcha-TTS、Kokoro 等（本地 ONNX），接口可扩展其他后端。功能特性如下：

| 类别     | 支持                                                                 |
| -------- | -------------------------------------------------------------------- |
| 部署方式 | **本地**（ONNX 推理）                                                |
| 合成方式 | 文本阻塞合成 `Call()`、`CallToFile()`；流式合成 `StreamingCall()`、`StartDuplexStream()` |
| 后端     | MATCHA_ZH / MATCHA_EN / MATCHA_ZH_EN / KOKORO_EN / KOKORO_ZH          |
| 语言     | 中文、英文、中英混合                                                 |
| 接口     | C++（`include/tts_service.h`）、Python（`spacemit_tts`）             |

支持的后端：

| 后端 | 语言 | 采样率 | 状态 |
|------|------|--------|------|
| MATCHA_ZH | 中文 | 22050Hz | ✓ |
| MATCHA_EN | 英文 | 22050Hz | ✓ |
| MATCHA_ZH_EN | 中英混合 | 16000Hz | ✓ |
| KOKORO_EN | 英文 | 24000Hz | ✓ |
| KOKORO_ZH | 中文（支持中英混合） | 24000Hz | ✓ |

## 2. 验证模型

按以下顺序完成依赖安装、模型准备与示例运行。

### 2.1. 安装依赖

- **编译环境**：CMake ≥ 3.16，C++17 编译器（GCC/Clang/MSVC）。
- **必选**：libsndfile、libfftw3、espeak-ng、libcurl；ONNX Runtime（需手动安装或指定路径）。

```bash
sudo apt-get update
sudo apt-get install -y build-essential cmake \
  libsndfile1-dev libfftw3-dev espeak-ng libcurl4-openssl-dev
```

**指定 ONNX Runtime 路径（可选）：**
```bash
cmake -B build -S . \
  -DONNXRUNTIME_INCLUDE_DIR=/path/to/onnxruntime/include \
  -DONNXRUNTIME_LIB="/path/to/onnxruntime/lib/libonnxruntime.so"
```

**可选：**
- **Python 绑定**：`pip install pybind11` 或 `apt install python3-pybind11`
- **流式示例（C++）**：需 audio 组件 + PortAudio，`apt install portaudio19-dev`。SDK 编译时默认开启

### 2.2. 下载模型

所有 backend 使用 `~/.cache/models/tts/` 下的独立缓存目录，首次运行自动下载。手动预置时按下列命令操作。

中文前端按需从 Gitee 获取 [cppjieba](https://gitee.com/spacemit-robotics/cppjieba) 和 [cpp-pinyin](https://gitee.com/spacemit-robotics/cpp-pinyin)，运行账号的词典缓存位于 `~/.cache/thirdparty/`。

编译时会核对 cppjieba 锁定的 limonp 提交。子模块缺失或版本不符时，在线构建会从 [Gitee 镜像](https://gitee.com/spacemit-robotics/limonp) 补齐，离线构建会报错。使用不含 Git 元数据的离线源码包时，请自行确认版本并备齐头文件。

**模型源**：进迭时空镜像 <https://archive.spacemit.com/spacemit-ai/model_zoo/tts/>

#### Matcha

```bash
mkdir -p ~/.cache/models/tts/matcha-tts && cd ~/.cache/models/tts/matcha-tts

wget https://archive.spacemit.com/spacemit-ai/model_zoo/tts/matcha-tts/matcha-icefall-zh-baker.tar.gz
wget https://archive.spacemit.com/spacemit-ai/model_zoo/tts/matcha-tts/matcha-icefall-en_US-ljspeech.tar.gz
wget https://archive.spacemit.com/spacemit-ai/model_zoo/tts/matcha-tts/matcha-icefall-zh-en.tar.gz
tar -xzf matcha-icefall-zh-baker.tar.gz
tar -xzf matcha-icefall-en_US-ljspeech.tar.gz
tar -xzf matcha-icefall-zh-en.tar.gz
rm -f *.tar.gz

wget https://archive.spacemit.com/spacemit-ai/model_zoo/tts/vocoder/vocos-22khz-univ.q.onnx
wget https://archive.spacemit.com/spacemit-ai/model_zoo/tts/vocoder/vocos-16khz-univ.q.onnx
```

压缩包内已含顶层目录，直接解压到 `matcha-tts/` 即可。`vocos-22khz-univ.q.onnx` 供 `matcha:zh` / `matcha:en`，`vocos-16khz-univ.q.onnx` 供 `matcha:zh-en`。

#### Kokoro

```bash
mkdir -p ~/.cache/models/tts/kokoro-tts && cd ~/.cache/models/tts/kokoro-tts

wget https://archive.spacemit.com/spacemit-ai/model_zoo/tts/kokoro/kokoro-v1.0-en.tar.gz
wget https://archive.spacemit.com/spacemit-ai/model_zoo/tts/kokoro/kokoro-v1.1-zh.tar.gz
tar -xzf kokoro-v1.0-en.tar.gz
tar -xzf kokoro-v1.1-zh.tar.gz
rm -f *.tar.gz
```

### 2.3. 测试

本节提供示例程序的编译与运行方式，便于开发者快速验证效果。使用前需先按下列两种方式之一完成编译，再运行对应示例。

- **在 SDK 中验证**（2.3.1）：在已拉取的 SpacemiT Robot SDK 工程内用 `mm` 编译，产物部署到 `output/staging`，适合整机集成或与 ASR、LLM 等模块联调。
- **独立构建下验证**（2.3.2）：在 TTS 组件目录下用 CMake 本地编译，不依赖完整 SDK，适合快速体验或在不使用 repo 的环境下使用。

#### 2.3.1. 在 SDK 中验证

**编译**：本组件已纳入 SpacemiT Robot SDK 时，在 SDK 根目录下执行。SDK 拉取与初始化见 [SpacemiT Robot SDK Manifest](https://github.com/spacemit-robotics/manifest)（使用 repo 时需先完成 `repo init`、`repo sync` 等）。

```bash
source build/envsetup.sh
cd components/model_zoo/tts
mm
```

构建产物会安装到 `output/staging`。

**运行**：运行前在 SDK 根目录执行 `source build/envsetup.sh`，使 PATH 与库路径指向 `output/staging`，然后可执行：

**C++ 简单合成：**
```bash
tts_file_demo
tts_file_demo -p "你好世界" -l matcha:zh-en
```

**Python 文件合成**（需已安装 Python 包或设置 PYTHONPATH 指向 SDK 构建产物）：
```bash
python python/examples/tts_file_demo.py
```

**流式合成**（SDK 编译时默认已开启）：
```bash
tts_stream_demo -p "自定义文本"
tts_stream_demo -l # 查看设备
tts_stream_demo -o 0 --output-rate 48000 --channels 2 -e matcha:zh-en # 默认流式tts体验
```

**Python 流式合成**（需已安装 `spacemit_tts`；播放时还需已安装 `spacemit_audio`）：

```bash
python python/examples/tts_stream_demo.py --no-play
python python/examples/tts_stream_demo.py -p "自定义文本"
```

#### 2.3.2. 独立构建下验证

在 TTS 组件目录下完成编译后，运行下列示例。

**C++ 简单合成（默认构建即包含）：**
```bash
cd /path/to/tts
mkdir -p build && cd build
cmake ..
make -j$(nproc)
./bin/tts_file_demo
./bin/tts_file_demo -p "你好世界" -l matcha:zh-en
```

**Python 文件合成：**
```bash
cd /path/to/tts
cmake --build build --target tts-install-python   # 或设置 PYTHONPATH
python python/examples/tts_file_demo.py
```

## 3. 应用开发

本章说明如何在自有工程中**集成 TTS 并调用 API**。环境与依赖见 [2.1](#21-安装依赖)，模型准备见 [2.2](#22-下载模型)，编译与运行示例见 [2.3](#23-测试)。

### 3.1. 构建与集成产物

无论通过 [2.3.1](#231-在-sdk-中验证)（SDK）或 [2.3.2](#232-独立构建下验证)（独立构建）哪种方式编译，完成后**应用开发所需**的库与头文件如下，集成时只需**包含头文件并链接对应库**：

| 产物 | 说明 |
| ---- | ---- |
| `include/tts_service.h` | **C++ API 头文件**，应用侧只需包含此头文件并链接下方库即可调用 |
| `build/lib/libtts.a` | C++ 核心库，链接时使用 |
| `build/python/spacemit_tts/` | Python 包，`cmake --build build --target tts-install-python` 安装后 `import spacemit_tts` |

示例可执行文件（非集成必需）：`build/bin/tts_file_demo`、`build/bin/tts_stream_demo`。运行与验证步骤见 [2.3.1](#231-在-sdk-中验证) 或 [2.3.2](#232-独立构建下验证)。

### 3.2. API 使用

**C++**：头文件 `include/tts_service.h` 为唯一 API 入口，实现为 PIMPL，无额外依赖。在业务代码中 `#include "tts_service.h"`，链接 `libtts.a`（及 ONNX Runtime、libsndfile 等），即可使用。

```cpp
#include "tts_service.h"
using namespace SpacemiT;

TtsConfig config = TtsConfig::Preset("matcha_zh_en");
config.speech_rate = 1.2f;
auto engine = std::make_shared<TtsEngine>(config);

auto result = engine->Call("你好世界");
if (result && result->IsSuccess()) result->SaveToFile("output.wav");

engine->StreamingCall("你好世界。今天天气很好。", callback);
```

**Python**：安装后 `import spacemit_tts`，详见 `python/examples/` 与 [API.md](API.md)。

```python
import spacemit_tts
spacemit_tts.synthesize_to_file("你好世界", "output.wav")
# 或
with spacemit_tts.Engine() as engine:
    result = engine.synthesize("你好世界")
    result.save("output.wav")
    print(result.duration_ms, result.rtf)
```

**CMake 集成**：将本组件作为子目录引入，并链接 `tts`、包含头文件路径即可。
```cmake
add_subdirectory(tts)
target_link_libraries(your_target PRIVATE tts)
target_include_directories(your_target PRIVATE ${TTS_SOURCE_DIR}/include)
```

## 4. 常见问题

| 现象 | 可能原因 | 处理 |
| --- | --- | --- |
| 首次合成明显慢 | 模型加载和 warmup 开销 | 以 warmup 后的合成 RTF 评估性能。 |
| 英文发音异常 | `espeak-ng` 缺失或热词未配置 | 安装 `espeak-ng`，必要时用 `--lexicon` 指定读法。 |
| 播放速度或音调异常 | 播放采样率与模型采样率不一致 | 用 `audio_demo play` 或 `AudioPlayer` 播放时开启重采样。 |
| Kokoro 初始化很慢 | 模型和音色加载开销较大 | 应用启动阶段预初始化，不要在每轮对话里反复创建引擎。 |

## 5. 版本与发布

版本以本组件文档或仓库 tag 为准。

| 版本   | 说明 |
| ------ | ---- |
| 1.0.0  | 提供 C++ / Python 接口，支持 Matcha-TTS、Kokoro、文件/流式合成。 |

## 6. 贡献方式

欢迎参与贡献：提交 Issue 反馈问题，或通过 Pull Request 提交代码。

- **编码规范**：C++ 代码遵循 [Google C++ 风格指南](https://google.github.io/styleguide/cppguide.html)。
- **提交前检查**：若仓库提供 lint 脚本，请在提交前运行并通过检查。

## 7. License

本组件源码文件头声明为 Apache-2.0，最终以本目录 `LICENSE` 文件为准。

## 8. 附录：性能指标

以下数据基于 K3 平台量化模型构建（`tts_file_demo --provider auto`）实测。每项运行 3 次，表中取 RTF 中位数对应结果；引擎初始化与 warmup 不计入处理时间。

默认 provider 路由：`matcha:zh` / `matcha:en` 使用 SpaceMIT EP 跑声学模型、CPU 跑 vocoder；`matcha:zh-en` 声学模型和 vocoder 都使用 SpaceMIT EP；Kokoro 当前使用 SpaceMIT EP。

`matcha:zh-en` 默认走 SpaceMIT EP 要求编译时的 spacemit-onnxruntime 为 2.0.8 及以上；更早的版本会把部分只量化了权重的卷积按 int8 激活计算、合成音质变差。这个判断在编译期完成（读 EP 头文件里的 `SpaceMITPROVIDER_VERSION`）：低于 2.0.8 时 auto 自动让 `matcha:zh-en` 的声学模型和 vocoder 走 CPU，不需要任何设置；升级或降级 spacemit-onnxruntime 后要重新编译才会跟着切换。只在想强制走 CPU 时设 `SPACEMIT_TTS_PROVIDER=cpu`；`SPACEMIT_TTS_TRACE=1` 会打印实际用的 provider 和编译时的 EP 版本（`ep_header_version`）。

| 后端 | 测试文本 | 音频时长 | 处理时间 | RTF |
|------|----------|----------|----------|-----|
| MATCHA_ZH | "这是一个语音合成测试" | 2565ms | 575ms | 0.22 |
| MATCHA_EN | "This is a longer English speech synthesis benchmark sentence for measuring real time factor on the K3 platform." | 6873ms | 1608ms | 0.23 |
| MATCHA_ZH_EN | "今天学Python" | 1920ms | 472ms | 0.25 |
| KOKORO_EN | "This is a spacemit k3 kokoro performance test." | 4950ms | 2026ms | 0.41 |
| KOKORO_ZH | "这是一个语音合成测试" | 3025ms | 870ms | 0.29 |

`MATCHA_ZH_EN` 一行为改用 SpaceMIT EP 后复测（K3，Bianbu 4.0.8，spacemit-onnxruntime 2.0.8+20261202）；同一块板上改动前（声学模型和 vocoder 都在 CPU）为 1320ms，RTF 0.69。

测试命令：`tts_file_demo -p "<text>" -l <engine> --provider auto`
