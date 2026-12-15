execute unless block ~ ~ ~ minecraft:barrel run return fail
execute if block ~ ~ ~ minecraft:barrel run scoreboard players set #temp1 int 1

##随机事件

execute store result score #random int run random value 1..1000

# 无事件 84%

# 友善生物 5%
execute if score #random int matches 1..50 positioned ~ ~1.0 ~ run function huala_huala:effects/passive_mobs

# 额外战利品 5.5%
execute if score #random int matches 51..105 run function huala_huala:effects/extra

# 敌对生物 3%
execute if score #random int matches 106..135 positioned ~ ~1.0 ~ run function huala_huala:effects/hostile_mobs

# 药水/状态	1%
execute if score #random int matches 136..145 run function huala_huala:effects/rand_status_effect

# 爆炸 0.5%
execute if score #random int matches 146..150 run function huala_huala:effects/tnt

# 大奖 0.5%
execute if score #random int matches 151..155 run function huala_huala:effects/grand_prize

# 额外5份战利品 0.5%
execute if score #random int matches 156..160 run function huala_huala:effects/5_extra
