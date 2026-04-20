import random
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Tuple

class UserBehaviorDataGenerator:
    PAGE_TYPES = ['product_detail', 'cart', 'checkout', 'payment_complete']
    
    def __init__(self, num_products: int = 30, num_users: int = 500):
        self.num_products = num_products
        self.num_users = num_users
        self.products = self._create_products_with_variance()
    
    def _create_products_with_variance(self) -> List[Dict]:
        products = []
        for i in range(1, self.num_products + 1):
            if i <= 5:
                conversion_profile = {
                    'name': f'爆款商品_{i}',
                    'bounce_rate': 0.15,
                    'add_to_cart_rate': 0.70,
                    'checkout_rate': 0.85,
                    'payment_rate': 0.95
                }
            elif i <= 10:
                conversion_profile = {
                    'name': f'优质商品_{i}',
                    'bounce_rate': 0.25,
                    'add_to_cart_rate': 0.55,
                    'checkout_rate': 0.75,
                    'payment_rate': 0.85
                }
            elif i <= 20:
                conversion_profile = {
                    'name': f'普通商品_{i}',
                    'bounce_rate': 0.40,
                    'add_to_cart_rate': 0.40,
                    'checkout_rate': 0.60,
                    'payment_rate': 0.70
                }
            else:
                conversion_profile = {
                    'name': f'问题商品_{i}',
                    'bounce_rate': 0.65,
                    'add_to_cart_rate': 0.20,
                    'checkout_rate': 0.35,
                    'payment_rate': 0.45
                }
            
            products.append({
                'product_id': i,
                **conversion_profile
            })
        
        return products
    
    def _generate_user_journey(self, user_id: int, product: Dict) -> List[Dict]:
        journey = []
        base_time = datetime.now() - timedelta(days=random.randint(0, 30))
        
        current_step = 'product_detail'
        journey.append({
            'user_id': user_id,
            'product_id': product['product_id'],
            'page_type': current_step,
            'timestamp': base_time.strftime('%Y-%m-%d %H:%M:%S')
        })
        
        if random.random() < product['bounce_rate']:
            return journey
        
        if random.random() < product['add_to_cart_rate']:
            current_step = 'cart'
            base_time += timedelta(minutes=random.randint(1, 10))
            journey.append({
                'user_id': user_id,
                'product_id': product['product_id'],
                'page_type': current_step,
                'timestamp': base_time.strftime('%Y-%m-%d %H:%M:%S')
            })
        else:
            return journey
        
        if random.random() < product['checkout_rate']:
            current_step = 'checkout'
            base_time += timedelta(minutes=random.randint(1, 5))
            journey.append({
                'user_id': user_id,
                'product_id': product['product_id'],
                'page_type': current_step,
                'timestamp': base_time.strftime('%Y-%m-%d %H:%M:%S')
            })
        else:
            return journey
        
        if random.random() < product['payment_rate']:
            current_step = 'payment_complete'
            base_time += timedelta(minutes=random.randint(1, 3))
            journey.append({
                'user_id': user_id,
                'product_id': product['product_id'],
                'page_type': current_step,
                'timestamp': base_time.strftime('%Y-%m-%d %H:%M:%S')
            })
        
        return journey
    
    def generate_data(self) -> pd.DataFrame:
        all_records = []
        
        for user_id in range(1, self.num_users + 1):
            product = random.choice(self.products)
            journey = self._generate_user_journey(user_id, product)
            all_records.extend(journey)
        
        additional_sessions = random.randint(50, 150)
        for _ in range(additional_sessions):
            user_id = random.randint(1, self.num_users)
            product = random.choice(self.products)
            journey = self._generate_user_journey(user_id + self.num_users + 1000, product)
            all_records.extend(journey)
        
        df = pd.DataFrame(all_records)
        df = df.sort_values(['user_id', 'timestamp']).reset_index(drop=True)
        
        return df
    
    def save_to_csv(self, filepath: str) -> None:
        df = self.generate_data()
        df.to_csv(filepath, index=False, encoding='utf-8')
        print(f"数据已保存至: {filepath}")
        print(f"共 {len(df)} 条记录")
        print(f"涉及 {df['user_id'].nunique()} 个用户")
        print(f"涉及 {df['product_id'].nunique()} 个商品")


if __name__ == "__main__":
    generator = UserBehaviorDataGenerator(num_products=30, num_users=500)
    generator.save_to_csv('user_behavior_logs.csv')
