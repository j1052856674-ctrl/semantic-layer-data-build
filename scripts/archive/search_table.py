import yaml
import sys

def search_table(physical_name):
    with open('data/index/physical-name-index.yml', 'r', encoding='utf-8') as f:
        index = yaml.safe_load(f)

    result = index['mappings'].get(physical_name)
    if result:
        print("物理表名: {}".format(physical_name))
        print("逻辑表 ID: {}".format(result['logical_id']))
        print("引擎: {}".format(result['engine']))
        print("文件路径: {}".format(result['file_path']))
        return True
    else:
        print("未找到: {}".format(physical_name))
        return False

if __name__ == '__main__':
    if len(sys.argv) > 1:
        search_table(sys.argv[1])
    else:
        # 测试搜索
        print("=== 搜索测试 ===")
        print("\n1. 搜索 Hive 表名（同名）:")
        search_table("lx_dwd.dwd_ord_eco_order_detail_df")

        print("\n2. 搜索 SR 表名（同名）:")
        search_table("lx_dwd.dwd_ord_eco_order_detail_df")

        print("\n3. 搜索 Hive 表名（异名 df）:")
        search_table("lx_dws.dws_mk_eco_buy_giftcard_detail_df")

        print("\n4. 搜索 SR 表名（异名 df1）:")
        search_table("lx_dws.dws_mk_eco_buy_giftcard_detail_df1")

        print("\n5. 搜索 Hive 表名（异库异名）:")
        search_table("lx_dwd.dwd_usr_all_user_flag_df")

        print("\n6. 搜索 SR 表名（异库异名）:")
        search_table("dp_fk_mart.dws_usr_all_flag_df")
