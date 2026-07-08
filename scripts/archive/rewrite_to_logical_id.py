import os
import re
import yaml
import glob

# 读取命名映射表
mapping = {}
with open('docs/naming-mapping.md', 'r', encoding='utf-8') as f:
    content = f.read()

# 解析映射表
lines = content.split('\n')
for line in lines:
    if '|' in line and 'table.' in line:
        parts = [p.strip() for p in line.split('|')]
        if len(parts) >= 7:
            chinese_name = parts[1]
            logical_id = parts[4]
            aliases_str = parts[5]
            if chinese_name and logical_id and 'table.' in logical_id:
                # 解析 aliases
                aliases = []
                try:
                    aliases_list = eval(aliases_str)
                    for alias in aliases_list:
                        if isinstance(alias, str):
                            aliases.append(alias)
                except:
                    pass
                mapping[chinese_name] = {
                    'logical_id': logical_id,
                    'aliases': aliases
                }

print("读取到 {} 个表的映射".format(len(mapping)))

# 处理每个 YAML 文件
generated = 0
for yml_file in glob.glob('data/tables/*.yml'):
    try:
        with open(yml_file, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)

        if not data:
            continue

        chinese_name = data.get('name', '')
        if not chinese_name:
            continue

        map_info = mapping.get(chinese_name)
        if not map_info:
            print('跳过 {}: 无映射'.format(chinese_name))
            continue

        logical_id = map_info['logical_id']
        aliases = map_info['aliases']

        # 构造新格式
        new_data = {
            'logical_id': logical_id,
            'logical_name': chinese_name,
            'aliases': aliases,
            'physical_instances': data.get('physical_instances', []),
            'fields': data.get('fields', []),
            'version': '1.0.0',
            'created_at': '2026-07-03T00:00:00Z',
            'updated_at': '2026-07-03T00:00:00Z',
            'updated_by': 'system'
        }

        # 写入新文件
        new_file = os.path.join('data/tables', '{}.yml'.format(logical_id))
        with open(new_file, 'w', encoding='utf-8') as f:
            yaml.dump(new_data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

        print('生成: {} ({} 字段)'.format(new_file, len(data.get('fields', []))))
        generated += 1
    except Exception as e:
        print('错误: {}'.format(e))

print('完成！共生成 {} 个 YAML 文件'.format(generated))
