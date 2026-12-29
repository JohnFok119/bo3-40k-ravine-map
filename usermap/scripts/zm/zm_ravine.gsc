// Start of the map on the server. Each area gets its own file under ravine/.
#using scripts\codescripts\struct;
#using scripts\shared\callbacks_shared;
#using scripts\shared\flag_shared;
#using scripts\shared\util_shared;

#insert scripts\shared\shared.gsh;
#insert scripts\shared\version.gsh;
#insert scripts\zm\_zm_utility.gsh;

#using scripts\zm\_load;
#using scripts\zm\_zm;
#using scripts\zm\_zm_utility;
#using scripts\zm\_zm_weapons;
#using scripts\zm\_zm_zonemgr;

#using scripts\zm\_zm_pack_a_punch;
#using scripts\zm\_zm_pack_a_punch_util;
#using scripts\zm\_zm_perk_additionalprimaryweapon;
#using scripts\zm\_zm_perk_deadshot;
#using scripts\zm\_zm_perk_doubletap2;
#using scripts\zm\_zm_perk_juggernaut;
#using scripts\zm\_zm_perk_quick_revive;
#using scripts\zm\_zm_perk_sleight_of_hand;
#using scripts\zm\_zm_perk_staminup;

#using scripts\zm\_zm_powerup_carpenter;
#using scripts\zm\_zm_powerup_double_points;
#using scripts\zm\_zm_powerup_fire_sale;
#using scripts\zm\_zm_powerup_free_perk;
#using scripts\zm\_zm_powerup_full_ammo;
#using scripts\zm\_zm_powerup_insta_kill;
#using scripts\zm\_zm_powerup_nuke;

#using scripts\zm\_zm_trap_electric;

#using scripts\zm\zm_usermap;
#using scripts\zm\zm_giant_cleanup_mgr; // takes zombies left far behind and puts them back into the round

#using scripts\zm\ravine\arena;
#using scripts\zm\ravine\dev;
#using scripts\zm\ravine\drop;
#using scripts\zm\ravine\hall;
#using scripts\zm\ravine\spawns;

function main()
{
	zm_usermap::main();

	level._zombie_custom_add_weapons = &custom_add_weapons;

	// One zone per area, named by mapgen/build_map.py. All open until the barriers work (ravine-C5).
	level.zones = [];
	level.zone_manager_init_func = &zone_init;
	level thread zm_zonemgr::manage_zones( Array( "landing_zone", "wreckage_zone", "cliff_zone", "pit_zone", "arena_zone", "hall_zone", "boss_zone" ) );
	level.pathdist_type = PATHDIST_ORIGINAL;

	// Zombies below this height count as fallen out of the world and are killed. The stock -1000 is above our arena.
	level.zombie_vars[ "below_world_check" ] = -3000;

	ravine_spawns::main();
	level thread ravine_drop::main();
	level thread ravine_arena::main();
	level thread ravine_hall::main();
	level thread ravine_dev::main();
}

function zone_init()
{
	level flag::init( "always_on" );
	level flag::set( "always_on" );
}

function custom_add_weapons()
{
	zm_weapons::load_weapon_spec_from_table( "gamedata/weapons/zm/zm_levelcommon_weapons.csv", 1 );
}
