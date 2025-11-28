Greetings!

I am excited to present my little project to interested parties.

We are talking about a highly customizable 'Bullet Heaven.' The point is that all data is held in .json files that the user can freely change to .txt and back,
which causes no problems for the program's operation. This allows the user to make changes, add or remove stages, enemies, weapons, and characters. Everything
is dynamically populated and used, so the user doesn't even have to worry about what's going on under the hood. I highly recommend making a copy of the .json
files before you start play with them so you protect yourself from breaking the game. Other than that... Have fun experimenting!
Now that we've got the explanation out of the way, let me help the dear viewer/user with said customizations:


Base Character.:
"name": {
      "name": "Name",                                               (Don't forget to capitalize this section)
      "icon": "character_assets/name/idle.png",                     (Recommended for organization's sake to make a folder that has the same name as the character)
      "tooltip": "HP: 150\nSpeed: 175\nStarting Weapon: w.name",    (Modify for proper tooltips. \n is to start a new line in the tooltip)
      "hp" : [150],
      "speed": 175,
      "sprite_size": [32, 32],
      "starting_weapon": "w.name",                                  (Modify to a weapon name that exists in .weapons.json)
      "animation_speed": 0.15,
      "animations": {                                               (No need to make separate folders for directions. Just name them in their correct sections correctly)
        "idle": [
          "character_assets/name/idle.png"
        ],
        "up": [
          "character_assets/name/up_0.png",
          "character_assets/name/up_1.png"
        ],
        "down": [
          "character_assets/name/down_0.png",
          "character_assets/name/down_1.png"
        ],
        "left": [
          "character_assets/name/left_0.png",
          "character_assets/name/left_1.png"
        ],
        "right": [
          "character_assets/name/right_0.png",
          "character_assets/name/right_1.png"
        ]
      }
    },
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
Base Enemy.:
"name": {
    "type": "ranged",                                               (Type can be melee as well. In that case signaled lines are not needed)
    "hp": 10,
    "speed": 75,
    "dmg": 10,
    "exp": 1,
    "animation_speed": 0.15,
    "attack_range": 300.0,                                          (In case that enemy is melee this line is not needed)
    "attack_cooldown": 5.0,                                         (In case that enemy is melee this line is not needed)
    "projectile_weapon": {                                          (In case that enemy is melee this whole section is not needed from here)
      "type": "projectile",
      "base_damage": 10,
      "projectile_speed": 150.0,
      "pierce_count": 1,
      "duration": 5.0,
      "range": 500.0,
      "loaded_image": "enemy_assets/name/attack.png",
      "base_rotation_offset": 90.0,
      "area_increase": 0.0
    },                                                              (To here)
    "animations": {
      "up": [
        "enemy_assets/name/up_0.png",
        "enemy_assets/name/up_1.png"
      ],
      "down": [
        "enemy_assets/name/down_0.png",
        "enemy_assets/name/down_1.png"
      ],
      "left": [
        "enemy_assets/name/left_0.png",
        "enemy_assets/name/left_1.png"
      ],
      "right": [
        "enemy_assets/name/right_0.png",
        "enemy_assets/name/right_1.png"
      ]
    }
  },
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
Base Stage.:
"stage_name": {
      "name": "Stage Name",                                     (Don't forget to capitalize this section)
      "background": "stage_name/background",
      "icon": "stage_assets/stage_name/desecrated_forest.png",
      "world_width": 20000.0,
      "world_height": 20000.0,
      "num_obstacles": 2000,                                    (Number of wanted obstacles on the stage. This will be the biggest contributor to stage load time)
      "min_obstacle_separation": 200,                           (Minimum amount of pixel distance between obstacles)
      "obstacles": [
        "assets/stage_assets/stage_name/obstacles/bush_0.png",  (Names of obstacle files listed. Program will select from these named options)
        "assets/stage_assets/stage_name/obstacles/bush_1.png"
      ],
      "enemies": [                                              (List of enemies in said stage)
        "boss",
        "enemy_1",
        "enemy_2"
      ],
      "stage_end_time": 301,                                    (How long the stage will go)
      "music": "desecrated_forest_theme",                       (Music has to be named in .audio.json to be read in and played correctly)
      "spawn_schedule": [                                       (2 type of spawning. Normal and Boss)
        {
          "time": 1,                                            (Normal Spawning requires a time at which that setting is live from, an enemy count and enemies)
          "count": 20,
          "enemies": {
            "enemy_1": 1.0
          }
        },
        {
          "time": 10,
          "count": 50,
          "enemies": {                                          (Enemy fractions should come out to 1.0 in total. This will give the likelihood of spawning that enemy)
            "enemy_1": 0.8,
            "enemy_2": 0.2
          }
        },
        {
          "time": 15,                                           (Boss Spawning only needs a time and the boss name you want to spawn in)
          "boss": "boss"
        },
      ]
    },
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
Weapons are a bit trickier, but worry not, dear viewer/user. I am here to help!
Currently, there are 4 type of weapons:
- Melee
- Projectile
- Orbital
- AoE

The reason why we need to make a distinction between the types is because different types require different attributes.
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
Base Weapon.:
"name": {
      "name": "Name",
      "icon": "weapon_assets/name.png",
      "type": "type",
      "image": "weapon_assets/name.png",
      "tooltip": "Type: Melee",                                 (Just as before you can start a new line in tooltips with "\n")
      "mouse_aim": false,                                       (Decides if aiming will happen towards/on mouse position or not)
      "animated": false,                                        (Decides if animation happens or not. If set to "true" then signaled lines are needed)
      "animation_speed": 20.0,                                  (If "animated" is set to "true" then this line decides how fast the animation frames are swapped)
      "animation_key": [                                        (If "animated" is set to "true" then this line decides what pictures are used for animation)
        "assets/weapon_assets/name/0.png",
        "assets/weapon_assets/name/1.png",
        "assets/weapon_assets/name/2.png"
      ],
      "base_rotation_offset": 45.0,                             (If picture for weapon has an offset with this line you can correct it)
      "base_damage": 20,                                        (How much damage the weapon will do by default. On levels you can increase this number)
      "base_cooldown": 2.0,                                     (Base cooldown in seconds)
      "levels": [                                               (The game only supports 6 levels so please keep that in mind)
        {
          "level": 1,                                           (In the level up section define the stat you want to increase. Bellow I provide a list of possible stats and how to increase them)
          "damage_multiplier": 1.0,                             (Damage increase is done with multiplication)
          "cooldown_reduction": 0.0,                            (Cooldown reduction is done with subtraction in seconds)
          "area_increase": 20.0,                                (Area increase is done with addition in pixels)
          "tooltip": "Type: Melee"                              (Level 1 tooltip should be the same as the base tooltip so at level up you can get the basic information)
        },
        {
          "level": 2,
          "damage_multiplier": 2.0,
          "cooldown_reduction": 0.0,
          "area_increase": 30.0,
          "tooltip": "Damage increase\nArea increase"
        },
        {
          "level": 3,
          "damage_multiplier": 2.0,
          "cooldown_reduction": 0.25,
          "area_increase": 40.0,
          "tooltip": "Cooldown reduction"
        },
        {
          "level": 4,
          "damage_multiplier": 3.0,
          "cooldown_reduction": 0.25,
          "area_increase": 50.0,
          "tooltip": "Damage increase\nArea increase"
        },
        {
          "level": 5,
          "damage_multiplier": 3.0,
          "cooldown_reduction": 0.5,
          "area_increase": 60.0,
          "tooltip": "Cooldown reduction"
        },
        {
          "level": 6,
          "damage_multiplier": 5.0,
          "cooldown_reduction": 0.5,
          "area_increase": 100.0,
          "tooltip": "Damage increase\nArea increase"
        }
      ]
    },
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
Melee Specific Stats.:
"target_area":              can be changed with:                (Can be one of the following options.
"target_area_change":                                            Relative means relative to the player. Absolute means screen directions.

                                                                 - Relative (Single Direction):
                                                                   "relative_front", "relative_back", "relative_left", "relative_right"

                                                                 - Relative (Multi-Direction):
                                                                   "relative_front_back", "relative_left_right", "relative_front_left_right"

                                                                 - Absolute (Single Direction):
                                                                   "absolute_up", "absolute_down", "absolute_left", "absolute_right"

                                                                 - Absolute (Multi-Direction):
                                                                   "absolute_up_down", "absolute_left_right", "absolute_up_left_right", "absolute_down_left_right", "absolute_up_down_left_right")
"base_swing_arc": 60.0,     can be changed with:                (Defines the area the weapons swing will cover in degrees)
"swing_arc_increase": 0.0,                                      (The increase is done with addition in degrees)
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
Projectile Specific Stats.:
"bounce": false,                                                (Projectiles if not mouse aimed will target the closest enemy. If bounce is toggled on pierce the weapon re-targets)
"base_pierce_count": 1,     can be changed with:                (Defines how many enemies the weapon can pass through before disappears)
"pierce_increase": 0,                                           (The increase is done with addition. If bounce is toggled on then this will increase the number of bounces)
"base_projectile_speed": 300.0,                                 (Defines the speed of the projectile)
"base_range": 500.0,                                            (Defines the range of the projectile)
"base_duration": 5.0,                                           (Defines the duration of the projectile)
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
Orbital Specific Stats.:
"base_orbitals": 1,         can be changed with:                (Defines the amount of instances that orbit the player)
"orbitals_increase": 0,                                         (The increase is done with addition)
"base_orbit_speed": 100,    can be changed with:                (Defines the speed of which the instances orbit with)
"orbit_speed_increase": 0.0,
"base_orbit_radius": 100.0, can be changed with:                (Defines how far away from the players center the instances orbit)
"orbit_radius_increase": 5.0,                                   (The increase is done with addition in pixels)
"base_duration": 5.0,       can be changed with:                (Defines the duration of the weapon)
"duration_increase": 0.0,                                       (The increase is done with addition in seconds)
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
Area of Effect Specific Stats.:
"target_random_enemy": true,                                    (Currently AoE can only target mouse position or random enemy. This toggle enables random enemy targeting)
"random_initial_rotation": true,                                (Random angle on the pictures that the animation or weapon use on weapon instance)
"num_spawns": 1,            can be changed with:                (Defines many instances spawn)
"num_spawns_increase": 0,                                       (The increase is done with addition)
------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------