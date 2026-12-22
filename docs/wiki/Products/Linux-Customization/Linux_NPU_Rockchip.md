> 来源: https://doc.kickpi.cn/Products/Linux-Customization/Linux_NPU_Rockchip/

# Rockchip NPU

# Rockchip NPU

Note

Allwinner 平台部署见 [Allwinner NPU](https://doc.kickpi.cn/Products/Linux-Customization/Linux_NPU_Allwinner/)，YOLOv5s 完整示例见 [NPU YOLOv5s 目标检测](https://doc.kickpi.cn/Products/Linux-Customization/Linux_NPU_YOLOV5S/)。

适用主板：K1 / K1B / K1MINI / K3 / K3B / K11C（1 TOPS）、K7 / K7C / K7S / K8 / K8D（6 TOPS）。

## 平台与组件支持

`rknn-toolkit2` 支持平台：

- RK3588 Series

- RK3576 Series

- RK3566 / RK3568 Series

- RK3562 Series

- RV1103 / RV1106

- RV1103B / RV1106B

- RV1126B

- RK2118

`rknn_model_zoo` 支持平台：

- 支持 `RK3562`、`RK3566`、`RK3568`、`RK3576`、`RK3588`、`RV1126B` 平台。

- 有限支持 `RV1103`、`RV1106`。

- 支持 `RV1109`、`RV1126`、`RK1808` 平台。

`rknn-llm` 支持平台：

- RK3588 Series

- RK3576 Series

- RK3562 Series

- RV1126B Series

瑞芯微 RK356X、RK3576、RK3588 系列芯片均内置独立 NPU（神经网络处理单元），其中 INT8 算力最高可达 1 TOPS、6 TOPS 级别，支持 TensorFlow、TF-Lite、PyTorch、Caffe、ONNX 等主流深度学习框架。具体参数请参考对应芯片数据手册。

NPU 专用于加速神经网络算法，适用于机器视觉、自然语言处理等场景。基于 RKNPU 的解决方案可覆盖面部跟踪、手势与姿态跟踪、图像分类、视频监控、自动语音识别（ASR）和高级驾驶员辅助系统（ADAS）等应用。

为方便基于 RKNPU 进行 AI 项目开发，瑞芯微官方提供了全套 RKNN 组件：

- RKNPU2：提供 `librknnrt.so` 等运行库，支持 C/C++ 编程接口，可直接用于 Linux、Android 系统下的 RKNN 模型部署与推理。

- RKNN Toolkit2：基于 Python 接口的开发套件，支持 x86、arm64 双平台，集成模型转换、量化、推理测试、性能与内存评估、量化精度分析、模型加密等功能；其中的 RKNN Toolkit Lite2 可在瑞芯微板卡上直接部署 RKNN 模型。

- RKNN 模型：瑞芯微基于自身 NPU 硬件架构定制的模型格式，在 Rockchip NPU 上具有更高的推理性能与运行效率。

- RKLLM-Toolkit：面向大语言模型（LLM）的专用套件，可在计算机上完成 Hugging Face 格式模型的量化与转换，输出适配 RKNPU 的 RKLLM 模型。

- RKNPU 驱动：提供 NPU 硬件与系统的接口程序，瑞芯微板卡固件已完成驱动适配，通常无需额外开发驱动。

此外，瑞芯微官方还提供了 [RKNN Model Zoo](https://github.com/airockchip/rknn_model_zoo) 模型仓库，包含 Python API 和 C API 示例，可参考例程快速部署。

官方文档：

- [rknn-toolkit2](https://github.com/airockchip/rknn-toolkit2/tree/master/doc)

- [rknn_model_zoo 文档](https://github.com/airockchip/rknn_model_zoo/tree/main/docs)

- [rknn-llm](https://github.com/airockchip/rknn-llm/tree/main/doc)

### PC 端 NPU 部署

#### rknn-toolkit2 环境部署

下载 RKNN 相关仓库
可通过命令行或云盘 [下载 RKNN 仓库](https://pan.baidu.com/s/1NGgTY1gzn4YxB3KTO4Efpw?pwd=gc66)。

```
# 新建 Projects 文件夹
mkdir Projects

# 进入该目录
cd Projects

# 下载 RKNN-Toolkit2 仓库
git clone https://github.com/airockchip/rknn-toolkit2.git --depth 1

# 下载 RKNN Model Zoo 仓库
git clone https://github.com/airockchip/rknn_model_zoo.git --depth 1

# 注意：
# 1. 参数 --depth 1 表示只克隆最近一次 commit
# 2. 如果遇到 git clone 失败，也可以直接在 GitHub 下载压缩包并解压到该目录

```

安装 Miniforge Conda

```
conda -V
# 参考输出：conda 23.3.1，表示 Miniforge conda 版本为 23.3.1
# 如果提示 conda: command not found，则表示未安装 Miniforge

wget -c https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh

chmod 755 Miniforge3-Linux-x86_64.sh
bash Miniforge3-Linux-x86_64.sh

source ~/miniforge3/bin/activate    # Miniforge 安装目录
# 成功后提示符会变成 (base) xxx@xxx:~$

conda create -n toolkit2 python=3.8
conda activate toolkit2
# 成功后提示符会变成 (toolkit2) xxx@xxx:~$

```

安装 RKNN-Toolkit2
通过 pip 源安装：

```
pip install rknn-toolkit2 -i https://pypi.org/simple

# 如果已安装，可通过以下命令升级
pip install rknn-toolkit2 -i https://pypi.org/simple --upgrade

```

通过本地 wheel 包安装：

```
# 进入 rknn-toolkit2 目录
cd Projects/rknn-toolkit2/rknn-toolkit2

# 根据 Python 版本和处理器架构选择 requirements 文件
# 其中 cpxx 是 Python 版本号
pip install -r packages/x86_64/requirements_cpxx.txt
# pip install -r packages/arm64/arm64_requirements_cpxx.txt

# 安装 RKNN-Toolkit2
# 根据 Python 版本和处理器架构选择 wheel 安装包
# 其中 x.x.x 是 RKNN-Toolkit2 版本号，cpxx 是 Python 版本号
pip install packages/x86_64/rknn_toolkit2-x.x.x-cpxx-cpxx-manylinux_2_17_x86_64.manylinux2014_x86_64.whl
# pip install packages/arm64/rknn_toolkit2-x.x.x-cpxx-cpxx-manylinux_2_17_aarch64.manylinux2014_aarch64.whl

```

验证安装：

```
# 进入 Python 交互模式
python
# 导入 RKNN 类
from rknn.api import RKNN

```

如果安装失败，请查阅《Rockchip_RKNPU_User_Guide_RKNN_SDK_CN.pdf》第 10.2 节“工具安装问题”。

#### rknn 模型转换

```
# 进入 rknn_model_zoo/examples/yolov5/model 目录
cd Projects/rknn_model_zoo/examples/yolov5/model

# 运行 download_model.sh 脚本，下载 yolov5 onnx 模型
# 例如，下载好的 onnx 模型路径为 model/yolov5s_relu.onnx
./download_model.sh

# 进入 rknn_model_zoo/examples/yolov5/python 目录
cd Projects/rknn_model_zoo/examples/yolov5/python

# 将原始 ONNX 模型转换为 RKNN 模型
# 用法: python convert.py model_path [rk3566|rk3588|rk3562] [i8/fp] [output_path]
python convert.py ../model/yolov5s_relu.onnx rk3588 i8 ../model/yolov5s_relu.rknn

```

#### rknn_model_zoo 交叉编译

编译环境安装

```
sudo apt install -y libopencv-dev git cmake make gcc g++ libsndfile1-dev

```

GCC 交叉编译工具链下载
板端为 64 位系统：

```
https://releases.linaro.org/components/toolchain/binaries/6.3-2017.05/aarch64-linux-gnu/gcc-linaro-6.3.1-2017.05-x86_64_aarch64-linux-gnu.tar.xz

```

板端为 32 位系统：

```
https://releases.linaro.org/components/toolchain/binaries/6.3-2017.05/arm-linuxgnueabihf/gcc-linaro-6.3.1-2017.05-x86_64_arm-linux-gnueabihf.tar.xz

```

目录结构示例：

```
Projects/
├── rknn-toolkit2/
├── rknn_model_zoo/
└── gcc-linaro-6.3.1-2017.05-x86_64_aarch64-linux-gnu/

```

交叉编译

```
# 添加到 build-linux.sh 脚本开头
GCC_COMPILER=Projects/gcc-linaro-6.3.1-2017.05-x86_64_aarch64-linux-gnu/bin/aarch64-linux-gnu

# 进入 rknn_model_zoo 目录
cd Projects/rknn_model_zoo

# 运行编译脚本
# 用法: ./build-linux.sh -t  -a  -d  [-b ] [-m]
# -t: target（rk356x/rk3588），rk3568/rk3566 统一为 rk356x
# -a: arch（aarch64/armhf）
# -d: demo name，对应 examples 目录下的子文件夹，如 yolov5、mobilenet
# -b: build_type（Debug/Release）
# -m: 启用 address sanitizer，需将 build_type 设为 Debug
./build-linux.sh -t rk356x -a aarch64 -d yolov5

```

### 主板端 NPU 部署

如果板端没有安装 RKNN Server 和 Runtime 库，或两者版本不一致，需要重新安装 RKNPU2 环境。

通常开发板默认已安装版本一致的 RKNPU2 环境。

Note

1. 使用动态维度输入的 RKNN 模型时，要求 RKNN Server 和 Runtime 库版本 ≥ 1.5.0。

2. RKNN Server、Runtime 库和 RKNN-Toolkit2 的版本应保持一致，建议安装最新版本。

#### 确认 RKNPU2 环境

```
# 查询 RKNPU2 驱动版本
dmesg | grep -i rknpu

# 启动 rknn_server
restart_rknn.sh
# 显示 start rknn server, version: x.x.x 表示启动成功

# 查询 rknn_server 版本
strings /usr/bin/rknn_server | grep -i "rknn_server version"

# 查询 librknnrt.so 版本
strings /usr/lib/librknnrt.so | grep -i "librknnrt version"

```

#### 安装 / 更新 RKNPU2 环境

```
# 在包含 Projects 目录的终端中执行
cd Projects/rknn-toolkit2/rknpu2
BOARD_ARCH=aarch64    # 32 位系统改为 armhf

# 拷贝 rknn_server 到主板
sudo cp runtime/Linux/rknn_server/${BOARD_ARCH}/usr/bin/* /usr/bin/

# 拷贝 librknnrt.so 到主板
sudo cp runtime/Linux/librknn_api/${BOARD_ARCH}/librknnrt.so /usr/lib/

# 赋予可执行权限
sudo chmod +x /usr/bin/rknn_server /usr/bin/start_rknn.sh /usr/bin/restart_rknn.sh

# 重启 rknn_server 服务
sudo restart_rknn.sh

```

#### rknn_model_zoo 板端编译

编译环境安装：

```
sudo apt install -y libopencv-dev git cmake make gcc g++ libsndfile1-dev

```

编译：

```
# 进入 rknn_model_zoo 目录
cd rknn_model_zoo

# 运行编译脚本
# 用法: ./build-linux.sh -t  -a  -d  [-b ] [-m]
# -t: target（rk356x/rk3588），rk3568/rk3566 统一为 rk356x
# -a: arch（aarch64/armhf）
# -d: demo name，如 yolov5、mobilenet
# -b: build_type（Debug/Release）
# -m: 启用 address sanitizer，需将 build_type 设为 Debug
./build-linux.sh -t rk356x -a aarch64 -d yolov5

```
