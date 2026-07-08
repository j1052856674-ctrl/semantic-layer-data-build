import shutil
import os

src = r'E:\语义层数据搭建'
dst = r'E:\语义层数据搭建-prod'

# Clean and recreate
if os.path.exists(dst):
    shutil.rmtree(dst)
os.makedirs(dst, exist_ok=True)

# Copy root files
for f in ['main.py', 'requirements.txt', 'pytest.ini', '.env.example']:
    shutil.copy2(os.path.join(src, f), dst)
    print(f'Copied: {f}')

# Copy src/
shutil.copytree(os.path.join(src, 'src'), os.path.join(dst, 'src'))
print('Copied: src/')

# Copy config/
shutil.copytree(os.path.join(src, 'config'), os.path.join(dst, 'config'))
print('Copied: config/')

# Copy skill
skill_src = os.path.join(src, '.claude', 'skills', 'semantic-sql-generation-workflow')
skill_dst = os.path.join(dst, '.claude', 'skills', 'semantic-sql-generation-workflow')
os.makedirs(os.path.dirname(skill_dst), exist_ok=True)
shutil.copytree(skill_src, skill_dst)
print('Copied: .claude/skills/semantic-sql-generation-workflow/')

# Generate README
with open(os.path.join(dst, 'README.md'), 'w', encoding='utf-8') as f:
    f.write("""# 语义层 SQL 生成项目

## 启动
```bash
python -m venv venv
venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
# 编辑 .env 配置生产环境参数
python main.py
```

## 目录
- src/ — API 服务端源码
- config/ — YAML 配置数据
- .claude/skills/semantic-sql-generation-workflow/ — Skill 定义
""")
print('Copied: README.md')

total = sum(len(files) for _, _, files in os.walk(dst))
print(f'\nDone! Total files: {total}')
