#友善生物

#不含：盔甲架，水生生物，流浪商人，行商羊驼，炽足兽，雪傀儡，铁傀儡

tellraw @s "\u00A7a触发事件：友善生物"
tellraw @s "不含：盔甲架，水生生物，流浪商人，行商羊驼，炽足兽，雪傀儡，铁傀儡"

execute store result score #sstempu int run random value 1..33

execute if score #sstempu int matches 1 run summon allay
execute if score #sstempu int matches 2 run summon armadillo
execute if score #sstempu int matches 3 run summon bat
execute if score #sstempu int matches 4 run summon camel
execute if score #sstempu int matches 5 run summon camel_husk
execute if score #sstempu int matches 6 run summon chicken
execute if score #sstempu int matches 7 run summon copper_golem
execute if score #sstempu int matches 8 run summon cow
execute if score #sstempu int matches 9 run summon donkey
execute if score #sstempu int matches 10 run summon happy_ghast ~ ~ ~ {Age:-24000}
execute if score #sstempu int matches 11 run summon horse
execute if score #sstempu int matches 12 run summon mooshroom
execute if score #sstempu int matches 13 run summon mule
execute if score #sstempu int matches 14 run summon parrot
execute if score #sstempu int matches 15 run summon pig
execute if score #sstempu int matches 16 run summon rabbit
execute if score #sstempu int matches 17 run summon sheep
execute if score #sstempu int matches 18 run summon skeleton_horse
execute if score #sstempu int matches 19 run summon sniffer
execute if score #sstempu int matches 20 run summon turtle
execute if score #sstempu int matches 21 run summon zombie_horse
execute if score #sstempu int matches 22 run summon goat
execute if score #sstempu int matches 23 run summon sulfur_cube
execute if score #sstempu int matches 24 run summon villager
execute if score #sstempu int matches 25 run summon cat
execute if score #sstempu int matches 26 run summon frog
execute if score #sstempu int matches 27 run summon ocelot
execute if score #sstempu int matches 28 run summon bee
execute if score #sstempu int matches 29 run summon fox
execute if score #sstempu int matches 30 run summon llama
execute if score #sstempu int matches 31 run summon panda
execute if score #sstempu int matches 32 run summon polar_bear
execute if score #sstempu int matches 33 run summon wolf

execute positioned ~ ~-1.0 ~ run fill ~-3.0 ~ ~-3.0 ~3.0 ~ ~3.0 glass replace #air
