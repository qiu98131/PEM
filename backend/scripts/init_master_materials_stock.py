import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.core.database import SessionLocal
from app.services.stock_movement_service import stock_movement_service


def main():
    print("==================================================================")
    print(" 制造管理系统 - 主物料批量转入库存 (方式B 自动建账)")
    print(" 规则: 自制件/部件/外协件 -> 零件库 (50件)")
    print("       外购件/标准件     -> 配套库 (200件)")
    print("       成品             -> 成品库 (10台)")
    print("==================================================================")

    db = SessionLocal()
    try:
        t0 = time.time()
        print("\n[1/3] 开始按方式B执行全厂主物料期初建账...")
        result = stock_movement_service.batch_initialize_stock_method_b(db=db)
        elapsed = time.time() - t0

        print("\n[2/3] 建账执行完成！统计结果如下:")
        print(f" - 物料总品类数: {result['total_materials']}")
        print(f" - 成功建账物料: {result['total_initialized']} 种")
        print(f" - 跳过已有库存: {result['total_skipped']} 种")
        print(f" - 累计入库件数: {result['total_pieces']} 件")
        print(f" - 耗时: {elapsed:.2f} 秒")

        print("\n[3/3] 各仓库建账明细:")
        for wh_name, count in result['by_warehouse'].items():
            print(f"   * {wh_name}: {count} 种物料")

        print("\n分类明细:")
        for cat, count in result['by_category'].items():
            print(f"   * 分类 [{cat}]: {count} 种")

        print("\n==================================================================")
        print(" 恭喜！主物料已全部合规转入各仓库，库存移动凭证已全部安全过账！")
        print("==================================================================")
    except Exception as e:
        db.rollback()
        print(f"\n[ERROR] 执行建账失败: {str(e)}")
        raise e
    finally:
        db.close()


if __name__ == "__main__":
    main()
