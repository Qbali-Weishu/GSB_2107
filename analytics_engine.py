import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum

class FunnelStage(Enum):
    PRODUCT_DETAIL = 'product_detail'
    CART = 'cart'
    CHECKOUT = 'checkout'
    PAYMENT_COMPLETE = 'payment_complete'

@dataclass
class ProductMetrics:
    product_id: int
    product_name: str
    total_visits: int
    bounce_count: int
    bounce_rate: float
    add_to_cart_count: int
    add_to_cart_rate: float
    checkout_count: int
    checkout_rate: float
    payment_count: int
    payment_rate: float
    
    def to_dict(self) -> Dict:
        return {
            'product_id': self.product_id,
            'product_name': self.product_name,
            'total_visits': self.total_visits,
            'bounce_count': self.bounce_count,
            'bounce_rate': round(self.bounce_rate * 100, 2),
            'add_to_cart_count': self.add_to_cart_count,
            'add_to_cart_rate': round(self.add_to_cart_rate * 100, 2),
            'checkout_count': self.checkout_count,
            'checkout_rate': round(self.checkout_rate * 100, 2),
            'payment_count': self.payment_count,
            'payment_rate': round(self.payment_rate * 100, 2)
        }

@dataclass
class WeaknessProduct:
    product_id: int
    product_name: str
    weak_stage: str
    current_rate: float
    site_average: float
    gap_percentage: float
    suggestion: str

@dataclass
class MergedWeaknessProduct:
    product_id: int
    product_name: str
    total_visits: int
    weak_stages: List[str]
    stage_details: List[Dict]
    primary_suggestion: str

class AnalyticsEngine:
    STAGE_ORDER = ['product_detail', 'cart', 'checkout', 'payment_complete']
    
    def __init__(self, weakness_threshold: float = 0.2):
        self.weakness_threshold = weakness_threshold
        self.site_average = None
        self.site_funnel_actual = None
        self.product_metrics = {}
        self.weakness_products = []
        self.product_names = {}
    
    def set_product_names(self, product_names: Dict[int, str]) -> None:
        self.product_names = product_names
    
    def load_data(self, filepath: str) -> pd.DataFrame:
        df = pd.read_csv(filepath, encoding='utf-8')
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        return df
    
    def _get_user_journeys(self, df: pd.DataFrame) -> pd.DataFrame:
        user_journeys = df.groupby(['user_id', 'product_id']).agg({
            'page_type': lambda x: list(x),
            'timestamp': 'min'
        }).reset_index()
        
        user_journeys['max_stage'] = user_journeys['page_type'].apply(
            lambda x: self._get_max_stage(x)
        )
        
        user_journeys['product_name'] = user_journeys['product_id'].apply(
            lambda x: self.product_names.get(x, f'商品_{x}')
        )
        
        return user_journeys
    
    def _get_max_stage(self, pages: List[str]) -> str:
        for stage in reversed(self.STAGE_ORDER):
            if stage in pages:
                return stage
        return 'product_detail'
    
    def calculate_product_metrics(self, df: pd.DataFrame) -> Dict[int, ProductMetrics]:
        user_journeys = self._get_user_journeys(df)
        
        product_metrics = {}
        
        for product_id in user_journeys['product_id'].unique():
            product_df = user_journeys[user_journeys['product_id'] == product_id]
            
            total_visits = len(product_df)
            
            bounce_count = len(product_df[product_df['max_stage'] == 'product_detail'])
            bounce_rate = bounce_count / total_visits if total_visits > 0 else 0
            
            add_to_cart_count = len(product_df[product_df['max_stage'].isin(['cart', 'checkout', 'payment_complete'])])
            add_to_cart_rate = add_to_cart_count / total_visits if total_visits > 0 else 0
            
            checkout_count = len(product_df[product_df['max_stage'].isin(['checkout', 'payment_complete'])])
            checkout_rate = checkout_count / add_to_cart_count if add_to_cart_count > 0 else 0
            
            payment_count = len(product_df[product_df['max_stage'] == 'payment_complete'])
            payment_rate = payment_count / checkout_count if checkout_count > 0 else 0
            
            product_name = self.product_names.get(product_id, f'商品_{product_id}')
            
            product_metrics[product_id] = ProductMetrics(
                product_id=product_id,
                product_name=product_name,
                total_visits=total_visits,
                bounce_count=bounce_count,
                bounce_rate=bounce_rate,
                add_to_cart_count=add_to_cart_count,
                add_to_cart_rate=add_to_cart_rate,
                checkout_count=checkout_count,
                checkout_rate=checkout_rate,
                payment_count=payment_count,
                payment_rate=payment_rate
            )
        
        self.product_metrics = product_metrics
        self._calculate_site_average(user_journeys)
        
        return product_metrics
    
    def _calculate_site_average(self, user_journeys: pd.DataFrame) -> None:
        total_visits = len(user_journeys)
        
        bounce_count = len(user_journeys[user_journeys['max_stage'] == 'product_detail'])
        bounce_rate = bounce_count / total_visits if total_visits > 0 else 0
        
        add_to_cart_count = len(user_journeys[user_journeys['max_stage'].isin(['cart', 'checkout', 'payment_complete'])])
        add_to_cart_rate = add_to_cart_count / total_visits if total_visits > 0 else 0
        
        checkout_count = len(user_journeys[user_journeys['max_stage'].isin(['checkout', 'payment_complete'])])
        checkout_rate = checkout_count / add_to_cart_count if add_to_cart_count > 0 else 0
        
        payment_count = len(user_journeys[user_journeys['max_stage'] == 'payment_complete'])
        payment_rate = payment_count / checkout_count if checkout_count > 0 else 0
        
        self.site_average = {
            'bounce_rate': bounce_rate,
            'add_to_cart_rate': add_to_cart_rate,
            'checkout_rate': checkout_rate,
            'payment_rate': payment_rate,
            'total_visits': total_visits
        }
        
        self.site_funnel_actual = {
            'product_detail': total_visits,
            'cart': add_to_cart_count,
            'checkout': checkout_count,
            'payment_complete': payment_count
        }
    
    def identify_weakness_products(
        self, 
        min_visits: int = 30,
        filter_low_volume: bool = True
    ) -> List[WeaknessProduct]:
        if not self.site_average or not self.product_metrics:
            raise ValueError("请先计算商品指标")
        
        weakness_products = []
        
        for product_id, metrics in self.product_metrics.items():
            if filter_low_volume and metrics.total_visits < min_visits:
                continue
            
            stages_to_check = [
                ('bounce_rate', '跳出率', metrics.bounce_rate, self.site_average['bounce_rate'], 
                 '建议优化商品详情页：提升主图吸引力、优化商品描述、增加用户评价展示'),
                ('add_to_cart_rate', '加购率', metrics.add_to_cart_rate, self.site_average['add_to_cart_rate'],
                 '建议优化加购环节：简化加购流程、增加促销信息展示、优化库存提示'),
                ('checkout_rate', '结算发起率', metrics.checkout_rate, self.site_average['checkout_rate'],
                 '建议优化结算环节：简化结算表单、增加多种支付方式、优化配送信息展示'),
                ('payment_rate', '支付完成率', metrics.payment_rate, self.site_average['payment_rate'],
                 '建议优化支付环节：排查支付渠道稳定性、优化支付流程、增加支付安全提示')
            ]
            
            for stage_key, stage_name, product_rate, site_rate, suggestion in stages_to_check:
                if stage_key == 'payment_rate' and metrics.checkout_count == 0:
                    continue
                
                if stage_key == 'checkout_rate' and metrics.add_to_cart_count == 0:
                    continue
                
                if stage_key == 'add_to_cart_rate' and metrics.total_visits == 0:
                    continue
                
                if stage_key == 'bounce_rate':
                    if product_rate > site_rate * (1 + self.weakness_threshold):
                        gap = (product_rate - site_rate) / site_rate if site_rate > 0 else 0
                        weakness_products.append(WeaknessProduct(
                            product_id=product_id,
                            product_name=metrics.product_name,
                            weak_stage=stage_name,
                            current_rate=product_rate,
                            site_average=site_rate,
                            gap_percentage=gap,
                            suggestion=suggestion
                        ))
                else:
                    if product_rate < site_rate * (1 - self.weakness_threshold):
                        gap = (site_rate - product_rate) / site_rate if site_rate > 0 else 0
                        weakness_products.append(WeaknessProduct(
                            product_id=product_id,
                            product_name=metrics.product_name,
                            weak_stage=stage_name,
                            current_rate=product_rate,
                            site_average=site_rate,
                            gap_percentage=gap,
                            suggestion=suggestion
                        ))
        
        self.weakness_products = sorted(weakness_products, key=lambda x: x.gap_percentage, reverse=True)
        return self.weakness_products
    
    STAGE_PRIORITY = {
        '跳出率': 0,
        '加购率': 1,
        '结算发起率': 2,
        '支付完成率': 3
    }
    
    def merge_weakness_products(
        self,
        weaknesses: Optional[List[WeaknessProduct]] = None
    ) -> List[MergedWeaknessProduct]:
        if weaknesses is None:
            weaknesses = self.weakness_products
        
        if not weaknesses:
            return []
        
        product_weaknesses = {}
        for w in weaknesses:
            if w.product_id not in product_weaknesses:
                product_weaknesses[w.product_id] = {
                    'product_id': w.product_id,
                    'product_name': w.product_name,
                    'weak_stages': [],
                    'stage_details': [],
                    'max_gap': 0.0,
                    'primary_suggestion': ''
                }
            
            product_weaknesses[w.product_id]['weak_stages'].append(w.weak_stage)
            product_weaknesses[w.product_id]['stage_details'].append({
                'stage': w.weak_stage,
                'current_rate': w.current_rate,
                'site_average': w.site_average,
                'gap': w.gap_percentage,
                'suggestion': w.suggestion
            })
            
            if w.gap_percentage > product_weaknesses[w.product_id]['max_gap']:
                product_weaknesses[w.product_id]['max_gap'] = w.gap_percentage
        
        merged_list = []
        for product_id, data in product_weaknesses.items():
            if product_id in self.product_metrics:
                total_visits = self.product_metrics[product_id].total_visits
            else:
                total_visits = 0
            
            sorted_indices = sorted(
                range(len(data['weak_stages'])),
                key=lambda i: self.STAGE_PRIORITY.get(data['weak_stages'][i], 999)
            )
            
            sorted_weak_stages = [data['weak_stages'][i] for i in sorted_indices]
            sorted_stage_details = [data['stage_details'][i] for i in sorted_indices]
            
            primary_suggestion = sorted_stage_details[0]['suggestion'] if sorted_stage_details else ''
            
            merged_list.append(MergedWeaknessProduct(
                product_id=data['product_id'],
                product_name=data['product_name'],
                total_visits=total_visits,
                weak_stages=sorted_weak_stages,
                stage_details=sorted_stage_details,
                primary_suggestion=primary_suggestion
            ))
        
        merged_list.sort(key=lambda x: len(x.weak_stages), reverse=True)
        
        return merged_list
    
    def get_funnel_data(self, product_id: Optional[int] = None) -> Dict:
        if not self.site_average or not self.site_funnel_actual:
            raise ValueError("请先计算商品指标")
        
        if product_id:
            if product_id not in self.product_metrics:
                raise ValueError(f"商品ID {product_id} 不存在")
            metrics = self.product_metrics[product_id]
            
            return {
                'product_detail': metrics.total_visits,
                'cart': metrics.add_to_cart_count,
                'checkout': metrics.checkout_count,
                'payment_complete': metrics.payment_count
            }
        else:
            return self.site_funnel_actual.copy()
    
    def export_results(self, output_path: str, merge_weaknesses: bool = True) -> None:
        metrics_list = [m.to_dict() for m in self.product_metrics.values()]
        metrics_df = pd.DataFrame(metrics_list)
        metrics_df.to_csv(f"{output_path}_product_metrics.csv", index=False, encoding='utf-8')
        
        if merge_weaknesses:
            merged_weaknesses = self.merge_weakness_products()
            
            merged_list = []
            for mw in merged_weaknesses:
                stages_str = ", ".join(mw.weak_stages)
                details_str = []
                for detail in mw.stage_details:
                    details_str.append(
                        f"{detail['stage']}: 当前{detail['current_rate']*100:.1f}% vs 全站{detail['site_average']*100:.1f}% (差距{detail['gap']*100:.1f}%)"
                    )
                
                merged_list.append({
                    'product_id': mw.product_id,
                    'product_name': mw.product_name,
                    'total_visits': mw.total_visits,
                    'weak_stages_count': len(mw.weak_stages),
                    'weak_stages': stages_str,
                    'stage_details': "; ".join(details_str),
                    'primary_suggestion': mw.primary_suggestion
                })
            
            if merged_list:
                merged_df = pd.DataFrame(merged_list)
                merged_df.to_csv(f"{output_path}_merged_weakness.csv", index=False, encoding='utf-8')
                print(f"合并短板商品清单已导出: {output_path}_merged_weakness.csv")
        else:
            weakness_list = [{
                'product_id': w.product_id,
                'product_name': w.product_name,
                'weak_stage': w.weak_stage,
                'current_rate(%)': round(w.current_rate * 100, 2),
                'site_average(%)': round(w.site_average * 100, 2),
                'gap(%)': round(w.gap_percentage * 100, 2),
                'suggestion': w.suggestion
            } for w in self.weakness_products]
            
            if weakness_list:
                weakness_df = pd.DataFrame(weakness_list)
                weakness_df.to_csv(f"{output_path}_weakness_products.csv", index=False, encoding='utf-8')
        
        print(f"商品指标已导出: {output_path}_product_metrics.csv")


if __name__ == "__main__":
    from data_generator import UserBehaviorDataGenerator
    
    generator = UserBehaviorDataGenerator(num_products=30, num_users=500)
    generator.save_to_csv('user_behavior_logs.csv')
    
    engine = AnalyticsEngine()
    engine.set_product_names(generator.get_product_names_dict())
    df = engine.load_data('user_behavior_logs.csv')
    metrics = engine.calculate_product_metrics(df)
    weaknesses = engine.identify_weakness_products()
    
    print(f"全站平均指标:")
    print(f"  - 总访问量: {engine.site_average['total_visits']}")
    print(f"  - 跳出率: {engine.site_average['bounce_rate']*100:.2f}%")
    print(f"  - 加购率: {engine.site_average['add_to_cart_rate']*100:.2f}%")
    print(f"  - 结算发起率: {engine.site_average['checkout_rate']*100:.2f}%")
    print(f"  - 支付完成率: {engine.site_average['payment_rate']*100:.2f}%")
    print(f"\n识别到 {len(weaknesses)} 个短板商品环节")
