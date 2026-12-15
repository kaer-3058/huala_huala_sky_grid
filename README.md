# 随机方块-网格空岛

包含两个玩法

## 玩法1

你可能在其他地方见过这样的地图，我用数据包把它复现了。

对应MC版本：26.3

![](https://s41.ax1x.com/2026/12/12/pupIn0O.jpg)

　

### 内容

除传送门外全方块随机。

每个方块周围都有不可见方块阻挡液体流动，玩家可以放置方块把它替换掉。

因此可能导致地狱传送门点不亮，把地狱门内部填满然后挖掉即可。

能找到的结构：要塞、下界要塞（下界）、废弃营地、古城、试炼大厅、猪灵堡垒（下界）、末地城（末地）

　

### 升级版本的方法

> [!CAUTION]
>
> 前排提醒：字多

<details>
<summary> 升级版本的方法 </summary>
由于所需的密度函数都是在26.3加入的，因此本数据包的最低适配版本就是26.3，只能升版本，不能降版本。

相关文件都在 `update` 文件夹下。

#### 1.获取方块id

运行 `get_block_id.py` 脚本获取指定版本的方块id。

会把方块id以文本文件形式输出在当前目录。

```bash
用法:
    python get_block_id.py <版本> [输出文件]

示例:
    python get_block_id.py 1.20.4
    python get_block_id.py 1.21.5 blocks-1.21.5.txt
```

注意：这是全部的方块id，其中含有你可能不希望出现在地图里的方块。比如：传送门、命令方块、下界合金块 等。

#### 2.计算对应的噪声采样分界点

运行 `point_number.py` 脚本，会以文本文件形式输出分界点值表。

可改参数（位置在第56行）：

 `n` ：方块id的数量。

 `outputfile` ：输出的文件名。默认为 "point_number.txt"，这个一般不用改。

#### 3.生成材料规则json文件

运行 `build_random_blocks_list.py` 脚本，可生成材料规则json文件。

可改参数：

 `DEFAULT_BLOCKS` ：方块id列表文件。

 `DEFAULT_POINTS` ：噪声采样分界点值表文件。

#### 4.把材料规则文件替换成新的

把新生成的 `random_blocks_list.json` 替换数据包目录下的 `data\huala_huala\worldgen\material_rule\random_blocks_list.json` 即可。

</details>

　

------

## 玩法2  桶世界

对应MC版本：26.3

![](https://s41.ax1x.com/2026/12/15/pu9Rbee.jpg)

　

### 内容

每个桶内随机一种物品1到10个，如果上限不足10个，则按上限来，比如铁镐只会出现一把。

必须是玩家打开桶，桶内才会刷物品，每个桶刷一次。

不会出现的物品：烈焰粉、烈焰棒、烈焰人刷怪蛋、打火石、末影之眼、末地传送门。

能找到的结构：要塞、下界要塞（下界）、废弃营地、古城、试炼大厅、猪灵堡垒（下界）、末地城（末地）。

打开桶的同时有概率触发随机事件。

　

### 模板与生成阶段（维护注意）

桶网格的地物模板用的是 `box-sky_grid_padded.nbt`（32×129×32）。地物模板会自动居中在区块最小角上，只有底面积至少 32×32 时，居中后才只覆盖当前区块；16×16 会写到相邻区块并覆盖其他结构（见 [MC数据包实验报告 - 2026.12.16.01.md](<MC数据包实验报告 - 2026.12.16.01.md>)）。

桶地物的 biome 阶段放在下标 2（`local_modifications`），早于所有结构（最早为下标 3），保证结构覆盖桶网格。修改基础结构 `box-sky_grid.nbt` 后，用 `update/随机方块-网格空岛（桶世界）/pad_structure.py` 重新生成 padded 模板。

　

### 升级版本的方法

<details>
<summary> 升级版本的方法 </summary>
#### 一、脚本用途

| 脚本                     | 作用                                  | 产出                          |
| ------------------------ | ------------------------------------- | ----------------------------- |
| `get_item_id.py`         | 拉该版本全部物品 ID（自动排除 air）   | `items-<版本>.txt`            |
| `get_item_stack_size.py` | 用官方 datagen 导出每个物品的堆叠上限 | `item_stack_size-<版本>.json` |
| `build_loot_table.py`    | 按列表 + 堆叠上限生成战利品表         | `random_item_loot_table.json` |

#### 二、升版本

```bash
cd <脚本所在的文件夹>

# 1. 物品清单
python get_item_id.py 26.4

# 2. 堆叠上限映射（没给 --jar 时下载到当前目录 server-<版本>.jar，存在即复用）
python get_item_stack_size.py 26.4

# 3. 战利品表（默认取最新的 item_stack_size-*.json）
python build_loot_table.py items-26.4.txt --exclude portal -o random_item_loot_table.json
```

三步都成功时大致会看到（数量随版本变化）：

```
已写入 ./items-26.4.txt（1700 个物品）          数据源 mcmeta@26.4-registries/item
物品总数: 1700   堆叠上限分布: 1→250 个, 16→70 个, 64→1380 个
  堆叠上限 1: 250 个 → 固定 1 个（不写 modifier）
  1652 个条目，每个概率 1/1652 ≈ 0.0605%
```

</details>

