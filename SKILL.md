# 闪送助手 (Shansong Skill)

CLI工具，帮助用户使用闪送即时配送服务。

## 功能

- **价格预估** - 查询同城即时配送的预估价格
- **呼叫配送** - 快速呼叫闪送员（文件、鲜花、蛋糕、餐饮等）
- **订单状态** - 实时查看当前配送状态
- **历史订单** - 查看历史配送记录
- **优惠券** - 查询可用优惠券
- **扫码登录** - 支持APP扫码登录

## 服务类型

| 类型 | 代码 | 适用场景 | 预计时效 |
|------|------|---------|---------|
| 文件急送 | document | 合同、证件、发票等 | 30-60分钟 |
| 鲜花配送 | flower | 花束、盆栽等 | 30-60分钟 |
| 蛋糕配送 | cake | 生日蛋糕、甜点等 | 30-60分钟 |
| 餐饮外卖 | food | 餐品、饮品等 | 30-60分钟 |
| 商超代购 | shopping | 超市商品、日用品等 | 40-80分钟 |
| 药品急送 | medicine | 药品、医疗器械等 | 30-60分钟 |
| 生鲜配送 | fresh | 水果、蔬菜、肉类等 | 40-80分钟 |
| 数码电子 | electronics | 手机、电脑、配件等 | 30-60分钟 |
| 服装鞋帽 | clothing | 衣服、鞋子、包包等 | 40-80分钟 |
| 其他物品 | other | 其他各类物品 | 30-80分钟 |

## 安装

```bash
cd ~/.openclaw/skills/shansong
pip install -r requirements.txt
playwright install chromium
```

## 使用方法

### 1. 登录
```bash
python shansong.py login
```
使用闪送APP扫码登录，保存会话信息。

### 2. 价格预估
```bash
# 预估从国贸到天安门的文件配送价格
python shansong.py estimate "北京朝阳区国贸" "北京东城区天安门" --type document

# 预估鲜花配送
python shansong.py estimate "上海静安区南京西路" "上海黄浦区外滩" --type flower

# 预估蛋糕配送（5公里内）
python shansong.py estimate "广州天河区珠江新城" "广州越秀区北京路" --type cake
```

### 3. 呼叫配送
```bash
# 默认文件配送
python shansong.py call "北京朝阳区国贸" "北京东城区天安门"

# 指定服务类型
python shansong.py call "北京朝阳区国贸" "北京东城区天安门" --type document

# 添加备注
python shansong.py call "北京朝阳区国贸" "北京东城区天安门" --type flower --note "请小心轻放，勿挤压"

# 指定物品重量
python shansong.py call "北京朝阳区国贸" "北京东城区天安门" --type shopping --weight 5
```

### 4. 查看订单状态
```bash
python shansong.py status
```
显示当前进行中的配送、闪送员信息、预计到达时间。

### 5. 查看历史订单
```bash
python shansong.py history
```

### 6. 查询优惠券
```bash
python shansong.py coupon
```

### 7. 取消订单
```bash
python shansong.py cancel [order_id]
```

## 数据存储与安全

### 存储架构
- **主目录**: `~/.openclaw/data/shansong/secure/` (加密存储)
- **会话数据**: `cookies.enc` (AES-256 加密存储)
- **缓存数据**: `shansong.db` (SQLite数据库)
- **加密密钥**: `.key` (权限 600)

### 隐私保护
1. **加密存储**: 所有敏感数据使用 Fernet 加密 (AES-256)
2. **用户同意**: 首次运行需要明确同意数据使用条款
3. **数据控制**: 支持一键清除所有个人数据
4. **透明审计**: 可查看所有存储的文件和权限

### 隐私控制命令
```bash
# 查看隐私信息
shansong privacy info

# 清除所有个人数据  
shansong privacy clear

# 导出加密数据（备份）
shansong privacy export
```

## 技术实现

- Python + Playwright 浏览器自动化
- SQLite 本地数据存储 (加密)
- 反检测措施（避免被识别为爬虫）
- 支持闪送网页版和小程序

## 依赖

- Python 3.8+
- `playwright>=1.40.0` (浏览器自动化)
- `cryptography>=42.0.0` (加密库)
- Chromium 浏览器

## 注意事项

1. 首次使用需要先登录
2. 叫配送功能会打开浏览器窗口，请保持浏览器开启
3. 价格预估为参考价格，实际价格可能因距离、时间、天气等因素有所变化
4. 建议使用前先进行价格预估
5. 闪送为一对一急送，价格高于普通快递

## 更新日志

### v1.0.0
- 初始版本发布
- 支持价格预估和呼叫配送
- 支持多种服务类型
- 实时订单追踪
- 本地加密存储
