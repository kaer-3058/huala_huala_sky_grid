#随机状态效果

#不含：瞬间治疗，瞬间伤害，中毒，凋零，饱和，幸运，霉运，不祥之兆，村庄英雄，蓄风，盘丝，渗浆，寄生

tellraw @s "触发事件：随机状态效果"
tellraw @s "不含：瞬间治疗，瞬间伤害，中毒，凋零，饱和，幸运，霉运，不祥之兆，村庄英雄，蓄风，盘丝，渗浆，寄生"

execute store result score #sstempu int run random value 1..25

execute if score #sstempu int matches 1 run effect give @s speed 25 3
execute if score #sstempu int matches 2 run effect give @s slowness 25 3
execute if score #sstempu int matches 3 run effect give @s haste 25 3
execute if score #sstempu int matches 4 run effect give @s mining_fatigue 25 3
execute if score #sstempu int matches 5 run effect give @s strength 25 3
execute if score #sstempu int matches 6 run effect give @s jump_boost 25 3
execute if score #sstempu int matches 7 run effect give @s nausea 25 3
execute if score #sstempu int matches 8 run effect give @s regeneration 25 3
execute if score #sstempu int matches 9 run effect give @s resistance 25 3
execute if score #sstempu int matches 10 run effect give @s fire_resistance 25 3
execute if score #sstempu int matches 11 run effect give @s water_breathing 25 3
execute if score #sstempu int matches 12 run effect give @s invisibility 25 3
execute if score #sstempu int matches 13 run effect give @s blindness 25 3
execute if score #sstempu int matches 14 run effect give @s night_vision 25 3
execute if score #sstempu int matches 15 run effect give @s hunger 25 3
execute if score #sstempu int matches 16 run effect give @s weakness 25 3
execute if score #sstempu int matches 17 run effect give @s health_boost 25 3
execute if score #sstempu int matches 18 run effect give @s absorption 25 3
execute if score #sstempu int matches 19 run effect give @s glowing 25 3
execute if score #sstempu int matches 25 run effect give @s levitation 25 3
execute if score #sstempu int matches 21 run effect give @s slow_falling 25 3
execute if score #sstempu int matches 22 run effect give @s conduit_power 25 3
execute if score #sstempu int matches 23 run effect give @s dolphins_grace 25 3
execute if score #sstempu int matches 24 run effect give @s darkness 25 3
execute if score #sstempu int matches 25 run effect give @s breath_of_the_nautilus 25 3
