// Start of the map on the server. Each area gets its own file under ravine/.
#using scripts\codescripts\struct;
#using scripts\shared\callbacks_shared;
#using scripts\shared\util_shared;

#insert scripts\shared\shared.gsh;
#insert scripts\shared\version.gsh;
#insert scripts\zm\_zm_utility.gsh;

#using scripts\zm\_load;
#using scripts\zm\_zm;
#using scripts\zm\_zm_utility;
#using scripts\zm\_zm_weapons;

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

#using scripts\zm\ravine\apart;
#using scripts\zm\ravine\arena;
#using scripts\zm\ravine\dev;
#using scripts\zm\ravine\drop;
#using scripts\zm\ravine\hall;
#using scripts\zm\ravine\journey;
#using scripts\zm\ravine\rounds;
#using scripts\zm\ravine\spawns;

function main()
{
	level.dog_rounds_allowed = 0; // regular zombies only; zm_usermap turns dogs on if nobody says
	zm_usermap::main();

	level._zombie_custom_add_weapons = &custom_add_weapons;

	level.pathdist_type = PATHDIST_ORIGINAL;

	// Zombies below this height count as fallen out of the world and are killed. The stock -1000 is above our arena.
	level.zombie_vars[ "below_world_check" ] = -3000;

	ravine_apart::main();
	ravine_spawns::main();
	level thread ravine_drop::main();
	level thread ravine_arena::main();
	level thread ravine_hall::main();
	ravine_journey::main();
	ravine_rounds::main(); // opens the zones; after the areas above, so their flags are made only once
	level thread ravine_dev::main();
}

function custom_add_weapons()
{
	zm_weapons::load_weapon_spec_from_table( "gamedata/weapons/zm/zm_levelcommon_weapons.csv", 1 );
}
