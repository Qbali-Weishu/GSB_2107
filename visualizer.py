import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.font_manager as fm
import numpy as np
import os
import platform
from typing import Dict, Optional, List
from analytics_engine import AnalyticsEngine, ProductMetrics

class FunnelVisualizer:
    STAGE_NAMES = {
        'product_detail': '商品详情页',
        'cart': '购物车',
        'checkout': '结算页',
        'payment_complete': '支付完成'
    }
    
    STAGE_ORDER = ['product_detail', 'cart', 'checkout', 'payment_complete']
    
    CHINESE_FONT_PRIORITY = [
        'Arial Unicode MS',
        'PingFang SC',
        'Hiragino Sans GB',
        'STHeiti',
        'Microsoft YaHei',
        'SimHei',
        'KaiTi',
        'SimSun',
        'Noto Sans CJK SC',
        'Source Han Sans CN',
        'WenQuanYi Micro Hei',
        'WenQuanYi Zen Hei'
    ]
    
    def __init__(self, figsize: tuple = (14, 8), font_name: Optional[str] = None):
        self.figsize = figsize
        self.font_name = font_name
        self._setup_chinese_font()
    
    def _setup_chinese_font(self) -> None:
        if self.font_name:
            font_names = [self.font_name]
        else:
            font_names = self.CHINESE_FONT_PRIORITY
        
        system_fonts = {f.name for f in fm.fontManager.ttflist}
        
        selected_font = None
        for font_name in font_names:
            if font_name in system_fonts:
                selected_font = font_name
                break
        
        if selected_font:
            plt.rcParams['font.sans-serif'] = [selected_font] + plt.rcParams['font.sans-serif']
            self.current_font = selected_font
        else:
            print(f"警告: 未找到中文字体，图表中的中文可能显示为方框。")
            print(f"建议安装以下字体之一: {', '.join(self.CHINESE_FONT_PRIORITY[:5])}")
            self.current_font = plt.rcParams['font.sans-serif'][0]
        
        plt.rcParams['axes.unicode_minus'] = False
    
    @classmethod
    def list_available_chinese_fonts(cls) -> List[str]:
        system_fonts = {f.name for f in fm.fontManager.ttflist}
        available = []
        for font_name in cls.CHINESE_FONT_PRIORITY:
            if font_name in system_fonts:
                available.append(font_name)
        return available
    
    @classmethod
    def list_all_fonts(cls) -> List[str]:
        return sorted({f.name for f in fm.fontManager.ttflist})
    
    def create_horizontal_funnel_comparison(
        self,
        site_funnel: Dict,
        product_funnel: Dict,
        product_name: str = "目标商品",
        output_path: Optional[str] = None,
        show_plot: bool = False
    ) -> plt.Figure:
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=self.figsize, gridspec_kw={'width_ratios': [1, 1]})
        
        self._plot_single_funnel(
            ax=ax1,
            funnel_data=site_funnel,
            title="全站平均漏斗",
            color='#4CAF50'
        )
        
        self._plot_single_funnel(
            ax=ax2,
            funnel_data=product_funnel,
            title=f"{product_name} 漏斗",
            color='#2196F3'
        )
        
        self._add_comparison_annotations(
            fig=fig,
            site_funnel=site_funnel,
            product_funnel=product_funnel
        )
        
        plt.suptitle('漏斗对比分析：全站平均 vs 单品', fontsize=16, fontweight='bold', y=0.98)
        plt.tight_layout(rect=[0, 0, 1, 0.95])
        
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
            print(f"漏斗图已保存至: {output_path}")
        
        if show_plot:
            plt.show()
        
        return fig
    
    def _plot_single_funnel(
        self,
        ax,
        funnel_data: Dict,
        title: str,
        color: str
    ):
        stages = self.STAGE_ORDER
        values = [funnel_data[stage] for stage in stages]
        
        max_value = max(values) if values else 1
        
        y_pos = np.arange(len(stages))
        
        widths = [v / max_value * 0.8 for v in values]
        
        for i, (stage, value, width) in enumerate(zip(stages, values, widths)):
            left = (0.9 - width) / 2
            
            rect = mpatches.FancyBboxPatch(
                (left, i - 0.35),
                width,
                0.7,
                boxstyle="round,pad=0.02",
                facecolor=color,
                alpha=0.8,
                edgecolor=color,
                linewidth=2
            )
            ax.add_patch(rect)
            
            conv_rate = 0
            if i == 0:
                conv_rate_label = "100.00%"
            else:
                conv_rate = value / values[i-1] if values[i-1] > 0 else 0
                conv_rate_label = f"{conv_rate*100:.2f}%"
            
            ax.text(
                0.45,
                i,
                f"{self.STAGE_NAMES[stage]}\n{value} 人\n转化率: {conv_rate_label}",
                ha='center',
                va='center',
                fontsize=10,
                fontweight='medium',
                color='white'
            )
        
        ax.set_xlim(0, 1)
        ax.set_ylim(-0.5, len(stages) - 0.5)
        ax.set_yticks(y_pos)
        ax.set_yticklabels([self.STAGE_NAMES[s] for s in stages], fontsize=10)
        ax.set_title(title, fontsize=12, fontweight='bold', pad=15)
        ax.set_xticks([])
        
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['bottom'].set_visible(False)
        ax.spines['left'].set_visible(False)
    
    def _add_comparison_annotations(
        self,
        fig,
        site_funnel: Dict,
        product_funnel: Dict
    ):
        comparisons = []
        site_values = [site_funnel[s] for s in self.STAGE_ORDER]
        product_values = [product_funnel[s] for s in self.STAGE_ORDER]
        
        for i, stage in enumerate(self.STAGE_ORDER):
            site_val = site_funnel[stage]
            product_val = product_funnel[stage]
            
            if site_val > 0:
                diff_percent = (product_val - site_val) / site_val * 100
            else:
                diff_percent = 0
            
            if i == 0:
                continue
            
            site_conv = site_values[i] / site_values[i-1] if site_values[i-1] > 0 else 0
            product_conv = product_values[i] / product_values[i-1] if product_values[i-1] > 0 else 0
            conv_diff = product_conv - site_conv
            
            comparisons.append({
                'stage': self.STAGE_NAMES[stage],
                'site_value': site_val,
                'product_value': product_val,
                'value_diff': diff_percent,
                'site_conv': site_conv * 100,
                'product_conv': product_conv * 100,
                'conv_diff': conv_diff * 100
            })
        
        comparison_text = "环节对比（转化率差异）:\n"
        for comp in comparisons:
            indicator = "↑" if comp['conv_diff'] > 0 else "↓" if comp['conv_diff'] < 0 else "="
            comparison_text += f"\n{comp['stage']}: 全站 {comp['site_conv']:.2f}% | 单品 {comp['product_conv']:.2f}% | 差异 {indicator}{abs(comp['conv_diff']):.2f}%"
        
        fig.text(
            0.5,
            0.01,
            comparison_text,
            ha='center',
            va='bottom',
            fontsize=9,
            bbox=dict(boxstyle='round', facecolor='lightgray', alpha=0.3)
        )
    
    def create_funnel_summary(
        self,
        engine: AnalyticsEngine,
        top_n_products: int = 5,
        output_path: Optional[str] = None
    ) -> plt.Figure:
        products = list(engine.product_metrics.values())
        sorted_products = sorted(products, key=lambda x: x.total_visits, reverse=True)[:top_n_products]
        
        n_plots = len(sorted_products) + 1
        fig, axes = plt.subplots(1, n_plots, figsize=(5 * n_plots, 8))
        
        site_funnel = engine.get_funnel_data()
        self._plot_summary_funnel(axes[0], site_funnel, "全站平均", '#4CAF50')
        
        colors = ['#2196F3', '#FF9800', '#9C27B0', '#00BCD4', '#E91E63']
        for i, (product, ax) in enumerate(zip(sorted_products, axes[1:])):
            product_funnel = engine.get_funnel_data(product.product_id)
            color = colors[i % len(colors)]
            self._plot_summary_funnel(
                ax, 
                product_funnel, 
                f"商品{product.product_id}", 
                color
            )
        
        plt.suptitle(f'漏斗分析概览（Top {top_n_products} 访问量商品）', fontsize=16, fontweight='bold', y=0.98)
        plt.tight_layout(rect=[0, 0, 1, 0.95])
        
        if output_path:
            plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
            print(f"汇总漏斗图已保存至: {output_path}")
        
        return fig
    
    def _plot_summary_funnel(self, ax, funnel_data, title, color):
        stages = self.STAGE_ORDER
        values = [funnel_data[stage] for stage in stages]
        max_value = max(values) if values else 1
        
        y_pos = np.arange(len(stages))
        
        for i, (stage, value) in enumerate(zip(stages, values)):
            width = value / max_value * 0.8
            left = (0.9 - width) / 2
            
            rect = mpatches.FancyBboxPatch(
                (left, i - 0.35),
                width,
                0.7,
                boxstyle="round,pad=0.02",
                facecolor=color,
                alpha=0.8,
                edgecolor=color
            )
            ax.add_patch(rect)
            
            conv_rate_label = ""
            if i == 0:
                conv_rate_label = "100.00%"
            else:
                conv_rate = value / values[i-1] if values[i-1] > 0 else 0
                conv_rate_label = f"{conv_rate*100:.1f}%"
            
            ax.text(
                0.45,
                i,
                f"{self.STAGE_NAMES[stage]}\n{value}人\n{conv_rate_label}",
                ha='center',
                va='center',
                fontsize=8,
                color='white'
            )
        
        ax.set_xlim(0, 1)
        ax.set_ylim(-0.5, len(stages) - 0.5)
        ax.set_yticks(y_pos)
        ax.set_yticklabels([self.STAGE_NAMES[s] for s in stages], fontsize=8)
        ax.set_title(title, fontsize=10, fontweight='bold')
        ax.set_xticks([])
        
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['bottom'].set_visible(False)
        ax.spines['left'].set_visible(False)


if __name__ == "__main__":
    print("可用中文字体:", FunnelVisualizer.list_available_chinese_fonts())
    
    from data_generator import UserBehaviorDataGenerator
    from analytics_engine import AnalyticsEngine
    
    generator = UserBehaviorDataGenerator(num_products=30, num_users=500)
    generator.save_to_csv('user_behavior_logs.csv')
    
    engine = AnalyticsEngine()
    engine.set_product_names(generator.get_product_names_dict())
    df = engine.load_data('user_behavior_logs.csv')
    metrics = engine.calculate_product_metrics(df)
    weaknesses = engine.identify_weakness_products()
    
    visualizer = FunnelVisualizer()
    print(f"当前使用字体: {visualizer.current_font}")
    
    site_funnel = engine.get_funnel_data()
    
    if weaknesses:
        weakest = weaknesses[0]
        product_funnel = engine.get_funnel_data(weakest.product_id)
        
        visualizer.create_horizontal_funnel_comparison(
            site_funnel=site_funnel,
            product_funnel=product_funnel,
            product_name=weakest.product_name,
            output_path='funnel_comparison.png',
            show_plot=False
        )
    
    visualizer.create_funnel_summary(
        engine=engine,
        top_n_products=5,
        output_path='funnel_summary.png'
    )
