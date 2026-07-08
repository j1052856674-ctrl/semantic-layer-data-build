import os
import yaml
import glob

def generate_index(tables_dir, output_path):
    index = {"mappings": {}}

    for yml_file in glob.glob(os.path.join(tables_dir, "table.*.yml")):
        try:
            with open(yml_file, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)

            if not data:
                continue

            logical_id = data.get('logical_id')
            file_path = os.path.relpath(yml_file, os.path.dirname(output_path))

            # 遍历所有物理实例
            for instance in data.get('physical_instances', []):
                physical_name = instance['physical_name']
                engine = instance['engine']

                index["mappings"][physical_name] = {
                    "logical_id": logical_id,
                    "engine": engine,
                    "file_path": file_path
                }

            print("索引: {} -> {} ({} instances)".format(
                logical_id, file_path,
                len(data.get('physical_instances', []))
            ))
        except Exception as e:
            print("错误 {}: {}".format(yml_file, e))

    # 写入索引文件
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        yaml.dump(index, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    print("\n索引生成完成: {}".format(output_path))
    print("共 {} 条物理表映射".format(len(index["mappings"])))

if __name__ == '__main__':
    generate_index("data/tables", "data/index/physical-name-index.yml")
