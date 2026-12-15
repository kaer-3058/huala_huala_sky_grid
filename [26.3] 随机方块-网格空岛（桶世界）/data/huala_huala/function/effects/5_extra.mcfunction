#额外5份战利品

tellraw @s "\u00A76触发事件：更多额外战利品"

fill ~-2.0 ~ ~-2.0 ~2.0 ~ ~2.0 glass replace #replaceable

loot spawn ~ ~1.0 ~ loot huala_huala:random_item_loot_table
loot spawn ~ ~1.0 ~ loot huala_huala:random_item_loot_table
loot spawn ~ ~1.0 ~ loot huala_huala:random_item_loot_table
loot spawn ~ ~1.0 ~ loot huala_huala:random_item_loot_table
loot spawn ~ ~1.0 ~ loot huala_huala:random_item_loot_table

summon firework_rocket ~ ~1.5 ~ {\
    FireworksItem:{\
        id:"minecraft:firework_rocket",\
        count:1,\
        components:{\
            "minecraft:fireworks": {\
                flight_duration:2,\
                explosions:[\
                    {\
                        colors:[14222854,14935575,890152,1128646],\
                        fade_colors:[14222854,14935575,890152,1128646],\
                        has_trail:true,\
                        shape:"small_ball"\
                    }\
                ]\
            }\
        }\
    },\
    Life:0,\
    LifeTime:15\
}