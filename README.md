<div align="center">

<img width="100%" src="evidence/hero.jpg" alt="桌上四季水晶球 · 轻转玻璃球，让四季在桌上相遇。"/>

<br/><br/>

<a href="https://github.com/Daachun/SolsticeGlobe/releases/latest/download/Solstice.apk"><img alt="下载 V1.0.0 APK" src="https://img.shields.io/badge/下载_APK-V1.0.0-61E1D3?style=for-the-badge&labelColor=102D41"/></a>
<a href="https://github.com/Daachun/SolsticeGlobe/releases/latest"><img alt="PICO Spatial" src="https://img.shields.io/badge/PICO-SPATIAL_6.3-85BCF9?style=for-the-badge&labelColor=102D41"/></a>
<a href="#film"><img alt="模拟器实录" src="https://img.shields.io/badge/观看短片-00m24s-FFC988?style=for-the-badge&labelColor=102D41"/></a>

<br/>

**春风吹开一扇门，夏天有鲸鱼游过屋顶。秋叶落下时，圣诞老人已经在路上。**

把它摆在桌前，随手转一转，等一位小访客。

</div>

<a id="film"></a>

## 🎬  看四季转过一圈

<table>
<tr><td width="76%" align="center">
<a href="https://github.com/Daachun/SolsticeGlobe/releases/latest/download/Seasons.mp4"><img width="100%" src="evidence/film.gif" alt="四季环游 · 横屏影片动态预览"/></a>
</td><td width="24%" align="center">
<a href="https://github.com/Daachun/SolsticeGlobe/releases/latest/download/Short.mp4"><img width="100%" src="evidence/reel.gif" alt="掌心四季 · 竖屏影片动态预览"/></a>
</td></tr>
<tr><td align="center"><b><a href="https://github.com/Daachun/SolsticeGlobe/releases/latest/download/Seasons.mp4">▶ 四季环游</a></b>　·　24 秒　·　横屏 1080p</td><td align="center"><b><a href="https://github.com/Daachun/SolsticeGlobe/releases/latest/download/Short.mp4">▶ 掌心四季</a></b>　·　16 秒</td></tr>
</table>

<p align="center"><sub>点击动态预览下载有声原片。画面录自 PICO 模拟器，配乐为本项目原创。拍摄时使用了不同季节的全景背景。</sub></p>

## 🌸  每一面，都是一场相遇

<img width="100%" src="evidence/cover.jpg" alt="春日蝴蝶、夏日鲸鱼、秋日猫头鹰和冬日雪橇"/>

| 🌸 春 · 花开 | ☀️ 夏 · 潮汐 | 🍁 秋 · 暮色 | ❄️ 冬 · 平安夜 |
|:---:|:---:|:---:|:---:|
| 粉色花瓣掠过树梢，蝴蝶从晨光里振翅 | 水光映上窗沿，鲸鱼游出天际 | 金叶打着旋，猫头鹰探出脑袋 | 烟囱冒起白烟，驯鹿拉着雪橇掠过屋顶 |

## ✨  伸手试试

- **一只手转动球身**，把想要的季节转到面前。两只手一起捏住，可以同时旋转和缩放。
- **轻按底座的图案**，看旧景从屋檐开始随光消散。再点一次当前季节，开关天气。
- **轻点玻璃**召唤访客。趁雪橇飞过时再点一下，看看礼物落在哪里。
- **拂过云团**，观察气流带走细小的云絮。换个位置看传送门，门内的景物也会跟着视角变化。
- **点底座的 i** 打开可独立拖动的说明卡。用系统窗口把手调节摆放高度，让底座贴齐桌面。

## 📦  安装

从 [最新版本](https://github.com/Daachun/SolsticeGlobe/releases/latest) 下载 **Solstice.apk**。这是一款面向 PICO 共享空间的原生体积应用，适用于支持相应 Spatial SDK 的系统。GitHub 版本使用 Android 调试签名，未包含拍摄控制接收器。

共享空间版由用户对齐桌面。底座会随缩放保持接触高度，应用不读取房间扫描数据。四季均使用固定高精度模型，无注视点切换。

<details>
<summary><b>🛠️  开发与复现</b></summary>

### 从源码构建

准备 JDK 17 或兼容版本、Android SDK 36 和 Gradle 所需的网络访问。仓库带有 Gradle 8.13 Wrapper、场景模型及已打包的材质，无需启动建模软件。

```powershell
./gradlew.bat :app:testDebugUnitTest :app:assembleDebug
./gradlew.bat assembleRelease
```

可安装调试包位于 `app/build/outputs/apk/debug/`。Release 构建留给发布平台签名。安装 Python 3.11 和 `requirements.txt` 中的依赖后，运行 `./build.ps1` 可同时校验模型、APK、访客轨迹并导出 `Solstice.apk`。

### 玻璃里的细节

- Kotlin、PICO Spatial SDK 6.3.4、原生 Compose 平面说明窗和体积窗口。
- 双层玻璃、环境照明、视角相关的 MatCap 与球内物体折射。双眼分别捕获球内场景，提取高亮后做横向和纵向模糊。
- 四季沿顶点噪声场消散，切面和散出的微粒共享季节色。访客有独立关节、定时登场和点按响应。
- `forge.py`、`typography.py` 和 `puppets.py` 生成模型。完整重制需要本机 PICO Spatial Editor 的 PICO Sans 字体。图标由 Blender 后台脚本 `emblem.py` 分层渲染。
- [模型面数和材质报告](evidence/mesh-report.json)　·　[材质工程](Optics)　·　[交互源码](app/src/main/java/studio/solstice/globe)

</details>

---

<div align="center"><b>桌上四季水晶球　·　Daachun</b><br/><sub>独立创作的 PICO 空间应用。PICO 及其产品名称和标识归相应权利人所有。</sub></div>
