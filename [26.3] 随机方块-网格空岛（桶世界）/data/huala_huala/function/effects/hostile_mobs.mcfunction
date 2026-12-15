#敌对生物

#不含：烈焰人，远古守卫者，幻翼，猪灵蛮兵，监守者，嘎枝，凋灵，末影龙

tellraw @s "\u00A7c触发事件：敌对生物"
tellraw @s "不含：烈焰人，远古守卫者，幻翼，猪灵蛮兵，监守者，嘎枝，凋灵，末影龙"

execute store result score #sstempu int run random value 1..36
execute if predicate {type:"random_chance",chance:0.0125} run scoreboard players set #sstempu int -1

execute if score #sstempu int matches 1 run summon bogged
execute if score #sstempu int matches 2 run summon breeze
execute if score #sstempu int matches 3 run summon creeper
execute if score #sstempu int matches 4 run summon creeper ~ ~ ~ {powered:true}
execute if score #sstempu int matches 5 run summon endermite
execute if score #sstempu int matches 6 run summon evoker
execute if score #sstempu int matches 7 run summon ghast
execute if score #sstempu int matches 8 run summon guardian
execute if score #sstempu int matches 9 run summon hoglin
execute if score #sstempu int matches 10 run summon husk
execute if score #sstempu int matches 11 run summon magma_cube
execute if score #sstempu int matches 12 run summon parched
execute if score #sstempu int matches 13 run summon pillager
execute if score #sstempu int matches 14 run summon ravager
execute if score #sstempu int matches 15 run summon shulker
execute if score #sstempu int matches 16 run summon silverfish
execute if score #sstempu int matches 17 run summon skeleton
execute if score #sstempu int matches 18 run summon skeleton_horse ~ ~ ~ {SkeletonTrap:1b}
execute if score #sstempu int matches 19 run summon slime
execute if score #sstempu int matches 20 run summon stray
execute if score #sstempu int matches 21 run summon vex
execute if score #sstempu int matches 22 run summon vindicator
execute if score #sstempu int matches 23 run summon witch
execute if score #sstempu int matches 24 run summon wither_skeleton
execute if score #sstempu int matches 25 run summon zoglin
execute if score #sstempu int matches 26 run summon zombie
execute if score #sstempu int matches 27 run summon zombie_villager
execute if score #sstempu int matches 28 run summon cave_spider
execute if score #sstempu int matches 29 run summon spider
execute if score #sstempu int matches 30 run summon drowned
execute if score #sstempu int matches 31 run summon enderman
execute if score #sstempu int matches 32 run summon piglin
execute if score #sstempu int matches 33 run summon zombified_piglin
execute if score #sstempu int matches 34 run summon giant
execute if score #sstempu int matches 35 run summon illusioner
execute if score #sstempu int matches 36 run summon rabbit ~ ~ ~ {RabbitType:99}

execute if score #sstempu int matches -1 run summon vindicator ~ ~ ~ {Johnny:true,CustomName:"Johnny"}

execute positioned ~ ~-1.0 ~ run fill ~-3.0 ~ ~-3.0 ~3.0 ~ ~3.0 tinted_glass replace #air
