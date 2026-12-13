## 随机方块-网格空岛

你可能在其他地方见过这样的地图，我用数据包把它复现了。

对应MC版本：26.3

![](https://s41.ax1x.com/2026/12/12/pupIn0O.jpg)

　

### 一些相关问题 Q&A

1. 液体不会自动流下。

   -> 属于设计。每个方块周围都有不可见方块阻挡液体流动，玩家可以放置方块把它替换掉。

2. 存在一些过宽的空隙或山脉状凸起。

   -> 目前属于未知原因，待日后修复

3. 存在一些不可挖掘方块。

   -> 属于设计。除传送门外全方块随机。

4. 要塞能找到吗？

   -> 可以。

5. 地狱传送门点不亮

   -> 不可见方块导致的。把地狱门内部填满然后挖掉即可。

　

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
