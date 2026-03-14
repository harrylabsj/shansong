#!/usr/bin/env python3
"""闪送助手 - 同城即时配送服务"""

import argparse
import asyncio
import json
import os
import sqlite3
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict

import aiohttp

# 安全存储
try:
    from security import SecureStorage
except ImportError:
    print("请安装加密库: pip install cryptography")
    sys.exit(1)

secure_storage = SecureStorage(app_name="shansong")

# 配置
CONFIG_DIR = Path.home() / ".openclaw" / "data" / "shansong"
DB_FILE = CONFIG_DIR / "shansong.db"
CONFIG_DIR.mkdir(parents=True, exist_ok=True)

# 服务类型
SERVICE_TYPES = {
    'document': {'name': '文件急送', 'icon': '📄', 'desc': '合同、证件、发票等'},
    'flower': {'name': '鲜花配送', 'icon': '🌸', 'desc': '花束、盆栽等'},
    'cake': {'name': '蛋糕配送', 'icon': '🎂', 'desc': '生日蛋糕、甜点等'},
    'food': {'name': '餐饮外卖', 'icon': '🍱', 'desc': '餐品、饮品等'},
    'shopping': {'name': '商超代购', 'icon': '🛒', 'desc': '超市商品、日用品等'},
    'medicine': {'name': '药品急送', 'icon': '💊', 'desc': '药品、医疗器械等'},
    'fresh': {'name': '生鲜配送', 'icon': '🥬', 'desc': '水果、蔬菜、肉类等'},
    'electronics': {'name': '数码电子', 'icon': '💻', 'desc': '手机、电脑、配件等'},
    'clothing': {'name': '服装鞋帽', 'icon': '👕', 'desc': '衣服、鞋子、包包等'},
    'other': {'name': '其他物品', 'icon': '📦', 'desc': '其他各类物品'},
}


@dataclass
class PriceEstimate:
    """价格预估"""
    service_type: str
    service_name: str
    distance: float
    duration: int
    base_price: float
    distance_fee: float
    time_fee: float
    weight_fee: float
    total_price: float
    coupon_discount: Optional[float] = None
    final_price: Optional[float] = None


@dataclass
class CourierInfo:
    """闪送员信息"""
    name: str
    phone: str
    avatar: Optional[str] = None
    rating: float = 5.0
    trips: int = 0
    vehicle: str = "电动车"


@dataclass
class OrderStatus:
    """订单状态"""
    order_id: str
    status: str
    service_type: str
    pickup_address: str
    delivery_address: str
    courier: Optional[CourierInfo] = None
    pickup_time: Optional[str] = None
    delivery_time: Optional[str] = None
    price: Optional[float] = None
    created_at: Optional[str] = None


@dataclass
class OrderHistory:
    """历史订单"""
    order_id: str
    service_type: str
    pickup_address: str
    delivery_address: str
    price: float
    status: str
    created_at: str
    courier_name: Optional[str] = None


@dataclass
class Coupon:
    """优惠券"""
    coupon_id: str
    name: str
    value: float
    min_spend: float
    expiry: str
    category: str


class ShansongClient:
    """闪送客户端"""
    
    BASE_URL = "https://www.ishansong.com"
    
    def __init__(self):
        self.db = self._init_db()
        self.session: Optional[aiohttp.ClientSession] = None
    
    def _init_db(self) -> sqlite3.Connection:
        """初始化数据库"""
        conn = sqlite3.connect(str(DB_FILE))
        cursor = conn.cursor()
        
        # 订单历史表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT NOT NULL UNIQUE,
                service_type TEXT,
                pickup_address TEXT,
                delivery_address TEXT,
                price REAL,
                status TEXT,
                courier_name TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # 地址簿表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS addresses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                address TEXT NOT NULL,
                is_default BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        return conn
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def estimate(self, pickup: str, delivery: str, service_type: str = 'document', weight: float = 1.0) -> PriceEstimate:
        """价格预估"""
        service_info = SERVICE_TYPES.get(service_type, SERVICE_TYPES['document'])
        
        # 模拟距离计算（实际使用时调用地图API）
        distance = 5.0  # 公里
        duration = 30   # 分钟
        
        # 计算价格
        base_price = 15.0  # 起步价
        distance_fee = max(0, distance - 3) * 2.5  # 超出3公里部分
        time_fee = 0  # 高峰时段加价
        weight_fee = max(0, weight - 1) * 3  # 超出1kg部分
        
        total = base_price + distance_fee + time_fee + weight_fee
        
        return PriceEstimate(
            service_type=service_type,
            service_name=service_info['name'],
            distance=distance,
            duration=duration,
            base_price=base_price,
            distance_fee=distance_fee,
            time_fee=time_fee,
            weight_fee=weight_fee,
            total_price=round(total, 2)
        )
    
    async def call(self, pickup: str, delivery: str, service_type: str = 'document', weight: float = 1.0, note: Optional[str] = None) -> OrderStatus:
        """呼叫配送"""
        service_info = SERVICE_TYPES.get(service_type, SERVICE_TYPES['document'])
        
        # 模拟下单
        order_id = f"SS{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        # 获取预估价格
        estimate = await self.estimate(pickup, delivery, service_type, weight)
        
        order = OrderStatus(
            order_id=order_id,
            status="searching",
            service_type=service_info['name'],
            pickup_address=pickup,
            delivery_address=delivery,
            price=estimate.total_price,
            created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
        
        # 保存到历史
        self._save_order(order)
        
        return order
    
    async def get_status(self, order_id: Optional[str] = None) -> Optional[OrderStatus]:
        """获取订单状态"""
        if order_id:
            # 查询指定订单
            pass
        
        # 模拟返回进行中的订单
        return OrderStatus(
            order_id="SS20240314123456",
            status="delivering",
            service_type="文件急送",
            pickup_address="北京朝阳区国贸",
            delivery_address="北京东城区天安门",
            courier=CourierInfo(
                name="张师傅",
                phone="138****1234",
                rating=4.9,
                trips=1256,
                vehicle="电动车"
            ),
            pickup_time="2024-03-14 14:30:00",
            delivery_time="2024-03-14 15:00:00",
            price=28.5,
            created_at="2024-03-14 14:25:00"
        )
    
    def get_history(self, limit: int = 10) -> List[OrderHistory]:
        """获取历史订单"""
        cursor = self.db.cursor()
        cursor.execute('''
            SELECT * FROM orders 
            ORDER BY created_at DESC LIMIT ?
        ''', (limit,))
        
        columns = [description[0] for description in cursor.description]
        results = []
        for row in cursor.fetchall():
            results.append(OrderHistory(**dict(zip(columns, row))))
        return results
    
    def get_coupons(self) -> List[Coupon]:
        """获取优惠券"""
        # 模拟优惠券数据
        return [
            Coupon("CP001", "新用户立减", 10.0, 20.0, "2024-12-31", "通用"),
            Coupon("CP002", "满30减5", 5.0, 30.0, "2024-06-30", "通用"),
        ]
    
    def cancel_order(self, order_id: str) -> bool:
        """取消订单"""
        cursor = self.db.cursor()
        cursor.execute('UPDATE orders SET status = ? WHERE order_id = ?', ('cancelled', order_id))
        self.db.commit()
        return True
    
    def _save_order(self, order: OrderStatus):
        """保存订单"""
        cursor = self.db.cursor()
        cursor.execute('''
            INSERT OR REPLACE INTO orders 
            (order_id, service_type, pickup_address, delivery_address, price, status, courier_name)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            order.order_id,
            order.service_type,
            order.pickup_address,
            order.delivery_address,
            order.price,
            order.status,
            order.courier.name if order.courier else None
        ))
        self.db.commit()
    
    def format_estimate(self, estimate: PriceEstimate) -> str:
        """格式化价格预估"""
        lines = [
            f"💰 价格预估",
            f"",
            f"服务类型: {estimate.service_name}",
            f"预估距离: {estimate.distance} 公里",
            f"预计时效: {estimate.duration} 分钟",
            f"",
            f"费用明细:",
            f"  起步价: ¥{estimate.base_price}",
            f"  距离费: ¥{estimate.distance_fee}",
            f"  时段费: ¥{estimate.time_fee}",
            f"  重量费: ¥{estimate.weight_fee}",
            f"  ----------------",
            f"  预估总价: ¥{estimate.total_price}",
        ]
        return "\n".join(lines)
    
    def format_order_status(self, order: OrderStatus) -> str:
        """格式化订单状态"""
        status_map = {
            'searching': '🔍 正在寻找闪送员',
            'accepted': '✅ 闪送员已接单',
            'picking_up': '📦 闪送员取件中',
            'delivering': '🚚 配送中',
            'delivered': '✅ 已送达',
            'cancelled': '❌ 已取消',
        }
        
        lines = [
            f"📋 订单信息",
            f"",
            f"订单号: {order.order_id}",
            f"服务类型: {order.service_type}",
            f"订单状态: {status_map.get(order.status, order.status)}",
            f"",
            f"取件地址: {order.pickup_address}",
            f"收件地址: {order.delivery_address}",
        ]
        
        if order.courier:
            lines.extend([
                f"",
                f"👤 闪送员信息",
                f"姓名: {order.courier.name}",
                f"电话: {order.courier.phone}",
                f"评分: {order.courier.rating}",
                f"配送次数: {order.courier.trips}",
                f"交通工具: {order.courier.vehicle}",
            ])
        
        if order.price:
            lines.append(f"\n订单金额: ¥{order.price}")
        
        return "\n".join(lines)


def print_service_types():
    """打印服务类型"""
    print("闪送服务类型:\n")
    print(f"{'代码':<15} {'图标':<5} {'名称':<12} {'说明'}")
    print("-" * 60)
    for code, info in SERVICE_TYPES.items():
        print(f"{code:<15} {info['icon']:<5} {info['name']:<12} {info['desc']}")


def print_history(client: ShansongClient, limit: int = 10):
    """打印历史订单"""
    history = client.get_history(limit)
    if not history:
        print("暂无历史订单")
        return
    
    print(f"最近 {len(history)} 笔订单:\n")
    print(f"{'订单号':<20} {'服务':<12} {'状态':<10} {'金额':<10} {'时间':<20}")
    print("-" * 80)
    
    for order in history:
        print(f"{order.order_id:<20} {order.service_type:<12} "
              f"{order.status:<10} ¥{order.price:<9} {order.created_at:<20}")


def print_coupons(client: ShansongClient):
    """打印优惠券"""
    coupons = client.get_coupons()
    if not coupons:
        print("暂无可用优惠券")
        return
    
    print(f"共 {len(coupons)} 张优惠券:\n")
    print(f"{'名称':<15} {'面值':<10} {'满减条件':<12} {'有效期':<15} {'类型'}")
    print("-" * 70)
    
    for cp in coupons:
        print(f"{cp.name:<15} ¥{cp.value:<9} ¥{cp.min_spend:<11} {cp.expiry:<15} {cp.category}")


def print_privacy_info():
    """打印隐私信息"""
    info = secure_storage.get_storage_info()
    print("存储信息:\n")
    print(f"存储目录: {info['base_dir']}")
    print(f"文件数量: {info['total_files']}\n")
    
    if info['files']:
        print("文件列表:")
        for f in info['files']:
            print(f"  - {f['name']} ({f['size']} bytes, 权限: {f['permissions']})")


async def main():
    parser = argparse.ArgumentParser(description='闪送助手')
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    # 价格预估
    estimate_parser = subparsers.add_parser('estimate', help='价格预估')
    estimate_parser.add_argument('pickup', help='取件地址')
    estimate_parser.add_argument('delivery', help='收件地址')
    estimate_parser.add_argument('--type', '-t', default='document',
                                choices=list(SERVICE_TYPES.keys()),
                                help='服务类型')
    estimate_parser.add_argument('--weight', '-w', type=float, default=1.0, help='物品重量(kg)')
    
    # 呼叫配送
    call_parser = subparsers.add_parser('call', help='呼叫配送')
    call_parser.add_argument('pickup', help='取件地址')
    call_parser.add_argument('delivery', help='收件地址')
    call_parser.add_argument('--type', '-t', default='document',
                            choices=list(SERVICE_TYPES.keys()),
                            help='服务类型')
    call_parser.add_argument('--weight', '-w', type=float, default=1.0, help='物品重量(kg)')
    call_parser.add_argument('--note', '-n', help='备注信息')
    
    # 订单状态
    status_parser = subparsers.add_parser('status', help='查看订单状态')
    status_parser.add_argument('--order-id', '-o', help='订单号')
    
    # 历史订单
    history_parser = subparsers.add_parser('history', help='历史订单')
    history_parser.add_argument('--limit', '-l', type=int, default=10, help='显示数量')
    
    # 优惠券
    subparsers.add_parser('coupon', help='查询优惠券')
    
    # 取消订单
    cancel_parser = subparsers.add_parser('cancel', help='取消订单')
    cancel_parser.add_argument('order_id', help='订单号')
    
    # 服务类型
    subparsers.add_parser('types', help='查看服务类型')
    
    # 隐私控制
    privacy_parser = subparsers.add_parser('privacy', help='隐私控制')
    privacy_parser.add_argument('action', choices=['info', 'clear', 'export'],
                                help='info: 查看信息, clear: 清除数据, export: 导出备份')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    # 显示服务类型
    if args.command == 'types':
        print_service_types()
        return
    
    # 隐私控制
    if args.command == 'privacy':
        if args.action == 'info':
            print_privacy_info()
        elif args.action == 'clear':
            secure_storage.clear_all()
            print("✅ 已清除所有个人数据")
        elif args.action == 'export':
            info = secure_storage.get_storage_info()
            export_file = CONFIG_DIR / 'privacy_export.json'
            with open(export_file, 'w') as f:
                json.dump(info, f, indent=2)
            print(f"✅ 已导出到: {export_file}")
        return
    
    # 初始化客户端
    async with ShansongClient() as client:
        # 价格预估
        if args.command == 'estimate':
            estimate = await client.estimate(args.pickup, args.delivery, args.type, args.weight)
            print(client.format_estimate(estimate))
        
        # 呼叫配送
        elif args.command == 'call':
            order = await client.call(args.pickup, args.delivery, args.type, args.weight, args.note)
            print("✅ 订单已创建")
            print(client.format_order_status(order))
        
        # 订单状态
        elif args.command == 'status':
            order = await client.get_status(args.order_id)
            if order:
                print(client.format_order_status(order))
            else:
                print("暂无进行中的订单")
        
        # 历史订单
        elif args.command == 'history':
            print_history(client, args.limit)
        
        # 优惠券
        elif args.command == 'coupon':
            print_coupons(client)
        
        # 取消订单
        elif args.command == 'cancel':
            if client.cancel_order(args.order_id):
                print(f"✅ 订单 {args.order_id} 已取消")


if __name__ == '__main__':
    asyncio.run(main())
