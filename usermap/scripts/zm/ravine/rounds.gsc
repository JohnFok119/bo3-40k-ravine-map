// The rounds in the ravine: which areas are open, where zombies come out, the pit gate, and power for the machines.
// The barriers, the spawn points and the shops are objects in the map, written by mapgen/rounds.py.
// This script owns the level flag "pit_open". "barrier_a" and "barrier_b" are set by the stock script when they are bought.
#using scripts\shared\array_shared;
#using scripts\shared\flag_shared;

#insert scripts\shared\shared.gsh;

#using scripts\zm\_zm_zonemgr;

#using scripts\zm\ravine\spawns;

#define PIT_ROUND			10		// the pit gate opens when this round ends
#define PIT_MESSAGE			"The way down is open"

// Where zombies come out, as the player sees it. East is ahead. Distances in units.
#define SPAWN_WALL_ONE_IN	6		// this many zombies for one that climbs down a wall
#define SPAWN_FRONT_PERCENT	80		// of those from the floor, how many come from ahead
#define SPAWN_AHEAD_NEAR	500
#define SPAWN_AHEAD_FAR		1600
#define SPAWN_REACH			1600	// behind and on the walls, no further than this
#define SPAWN_NEVER_WITHIN	350		// of any living player
#define RAVINE_LOWEST		-100	// the dark arena lies under the ravine; its spawn points are not ours

#namespace ravine_rounds;

function main()
{
	init_flag( "barrier_a" );
	init_flag( "barrier_b" );
	init_flag( "pit_open" );

	ravine_spawns::add_rule( "landing_zone", &pick_spot );
	ravine_spawns::add_rule( "wreckage_zone", &pick_spot );
	ravine_spawns::add_rule( "cliff_zone", &pick_spot );

	level.zone_manager_init_func = &zone_init;
	level thread zm_zonemgr::manage_zones( Array( "landing_zone" ) );

	level thread pit_gate();
	level thread power_on();
}

// Making a flag that exists would reset it, and other scripts wait on these.
function init_flag( name )
{
	if ( !level flag::exists( name ) )
	{
		level flag::init( name );
	}
}

// Every area is one zone, named by mapgen/build_map.py. A zone opens with its flag; a player in a closed one is killed.
function zone_init()
{
	zm_zonemgr::add_adjacent_zone( "landing_zone", "wreckage_zone", "barrier_a" );
	zm_zonemgr::add_adjacent_zone( "wreckage_zone", "cliff_zone", "barrier_b" );
	zm_zonemgr::add_adjacent_zone( "cliff_zone", "pit_zone", "pit_open" );
	zm_zonemgr::add_adjacent_zone( "pit_zone", "arena_zone", "descent_done" );
	zm_zonemgr::add_adjacent_zone( "arena_zone", "hall_zone", "dark_cleared" );
	zm_zonemgr::add_adjacent_zone( "hall_zone", "boss_zone", "boss_started" );
}

// No power switch in this map. The stock script turns every perk machine and Pack-a-Punch on when this flag is set.
function power_on()
{
	level flag::wait_till( "initial_blackscreen_passed" ); // by now every machine is waiting for it
	level flag::set( "power_on" );
}

// ------------------------------------------------------------------------------------------------- the pit gate

function pit_gate()
{
	foreach ( solid in GetEntArray( "ravine_pit_gate", "targetname" ) )
	{
		solid DisconnectPaths();
	}

	level endon( "end_game" );
	while ( !level flag::get( "pit_open" ) )
	{
		level waittill( "end_of_round" ); // level.round_number is still the round that ended
		if ( level.round_number >= PIT_ROUND )
		{
			open_pit_gate();
		}
	}
}

function open_pit_gate()
{
	if ( level flag::get( "pit_open" ) )
	{
		return;
	}
	remove_solids( "ravine_pit_gate" );
	level flag::set( "pit_open" );
	foreach ( player in GetPlayers() )
	{
		player IPrintLnBold( PIT_MESSAGE );
	}
}

function remove_solids( name )
{
	foreach ( solid in GetEntArray( name, "targetname" ) )
	{
		solid ConnectPaths();
		solid Delete();
	}
}

// ------------------------------------------------------------------------------------------------- developer jump

// Opens everything on the way to an area, for nothing, as if the players had got there. Read by ravine/dev.gsc.
function open_up_to( area )
{
	areas = Array( "landing", "wreckage", "cliff", "pit", "arena", "hall", "boss" );
	flags = Array( "barrier_a", "barrier_b", "pit_open", "descent_done", "dark_cleared", "boss_started" );
	for ( i = 0; i < flags.size && areas[ i ] != area; i++ )
	{
		if ( flags[ i ] == "pit_open" )
		{
			open_pit_gate();
		}
		else
		{
			open_barrier( flags[ i ] ); // only the first two have one
			init_flag( flags[ i ] );
			level flag::set( flags[ i ] );
		}
	}
	zm_zonemgr::enable_zone( area + "_zone" );
}

function open_barrier( flag_name )
{
	foreach ( trig in GetEntArray( "zombie_debris", "targetname" ) )
	{
		if ( IsDefined( trig.script_flag ) && trig.script_flag == flag_name )
		{
			trig notify( "kill_debris_prompt_thread" );
			remove_solids( trig.target );
			trig Delete();
		}
	}
}

// ------------------------------------------------------------------------------------------------- spawn points

// The rule for the three ravine zones, see ravine/spawns.gsc. Mostly from ahead, some from behind, some down the walls.
function pick_spot( spots, player )
{
	ahead = [];		// the right distance in front
	near_front = [];		// in front but nearer than that: better than nothing at the end of an area
	behind = [];
	walls = [];
	furthest = undefined;
	most = -1;
	foreach ( spot in spots )
	{
		if ( spot.origin[ 2 ] < RAVINE_LOWEST )
		{
			continue;
		}
		apart = nearest_player( spot.origin );
		if ( apart > most )
		{
			most = apart;
			furthest = spot;
		}
		if ( apart < SPAWN_NEVER_WITHIN )
		{
			continue;
		}
		east = spot.origin[ 0 ] - player.origin[ 0 ];
		if ( IsDefined( spot.script_parameters ) && spot.script_parameters == "wall" )
		{
			if ( Abs( east ) <= SPAWN_REACH )
			{
				walls[ walls.size ] = spot;
			}
		}
		else if ( east > 0 )
		{
			if ( east >= SPAWN_AHEAD_NEAR && east <= SPAWN_AHEAD_FAR )
			{
				ahead[ ahead.size ] = spot;
			}
			else if ( east < SPAWN_AHEAD_NEAR )
			{
				near_front[ near_front.size ] = spot;
			}
		}
		else if ( east >= 0 - SPAWN_REACH )
		{
			behind[ behind.size ] = spot;
		}
	}

	if ( walls.size > 0 && RandomInt( SPAWN_WALL_ONE_IN ) == 0 )
	{
		return array::random( walls );
	}
	if ( ahead.size == 0 )
	{
		ahead = near_front;
	}
	if ( ahead.size > 0 && ( behind.size == 0 || RandomInt( 100 ) < SPAWN_FRONT_PERCENT ) )
	{
		return array::random( ahead );
	}
	if ( behind.size > 0 )
	{
		return array::random( behind );
	}
	if ( walls.size > 0 )
	{
		return array::random( walls );
	}
	return furthest; // a player at every spot
}

function nearest_player( origin )
{
	least = 1000000;
	foreach ( player in GetPlayers() )
	{
		if ( player.sessionstate == "playing" )
		{
			apart = Distance( origin, player.origin );
			if ( apart < least )
			{
				least = apart;
			}
		}
	}
	return least;
}
