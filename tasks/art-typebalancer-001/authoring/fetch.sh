set -eu
curl -fsSL --retry 3 'https://github.com/LingDong-/qiji-font/releases/download/0.0.4/qiji.ttf' -o qiji.ttf
curl -fsSL --retry 3 'https://raw.githubusercontent.com/LingDong-/qiji-font/master/LICENSE' -o Qiji.OFL
src='https://raw.githubusercontent.com/google/fonts/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl/zhimangxing'
curl -fsSL --retry 3 "$src/OFL.txt" -o Zhi.OFL
curl -fsSL --retry 3 "$src/ZhiMangXing-Regular.ttf" -o Zhi.ttf
curl -fsSL --retry 3 https://www.unicode.org/Public/17.0.0/ucd/Unihan.zip -o Unihan.zip
curl -fsSL --retry 3 https://www.unicode.org/license.txt -o Unicode.license
lx='https://raw.githubusercontent.com/lxgw/LxgwWenKai/b3c80faad2a95745a1733ca96efabf3c169b3746'
curl -fsSL --retry 3 "$lx/fonts/TTF/LXGWWenKai-Regular.ttf" -o lx.ttf
curl -fsSL --retry 3 "$lx/OFL.txt" -o LX.OFL
