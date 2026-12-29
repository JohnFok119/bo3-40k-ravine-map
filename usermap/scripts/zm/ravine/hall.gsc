// The library hall: the last shop, and the door to the boss.
// The door opens once every living player has stood in the circle for a moment, and locks when all of them are through.
// The perk machines and the Pack-a-Punch are stock ones, placed by mapgen/rounds.py. Zombies are kept out by a wall only they
// feel (clip_ai), in the library gate.
#using scripts\codescripts\struct;
#using scripts\shared\flag_shared;
#using scripts\shared\laststand_shared;

#insert scripts\shared\shared.gsh;

#using scripts\zm\_zm_score;
#using scripts\zm\_zm_utility;

// Numbers to change after playing.
#define READY_SECONDS		5
#define DOOR_SECONDS		4
#define AMMO_COST			2500

// The same numbers as mapgen/lower.py.
#define BOSS_ROOM_EAST		-40 // players west of this are through the door
#define BOSS_DEPTH			-1900 // and below this
#define SOUND_DOOR			"zmb_heavy_door_open"

#namespace ravine_hall;

function main()
{
	if ( !level flag::exists( "boss_started" ) )
	{
		level flag::init( "boss_started" );
	}
	level flag::init( "boss_door_locked" );
	level thread ammo_table();

	level endon( "end_game" );
	level flag::wait_till( "initial_blackscreen_passed" );
	circle = struct::get( "ready_circle", "targetname" );
	wait_for_everybody_in( circle );
	level flag::set( "boss_started" );
	while ( true )
	{
		move_door( 1 );
		while ( !everybody_through() )
		{
			wait 0.25;
		}
		move_door( -1 );
		if ( everybody_through() )
		{
			break;
		}
		// Somebody ran back while it closed. Locked out up there they could never finish the game, so it opens again.
	}
	level flag::set( "boss_door_locked" );
}

// ------------------------------------------------------------------------------------------------- the door

function living_players()
{
	living = [];
	foreach ( player in GetPlayers() )
	{
		if ( player.sessionstate == "playing" )
		{
			living[ living.size ] = player;
		}
	}
	return living;
}

// Every living player on their feet in the circle, for READY_SECONDS on end. Somebody who is down has to be revived first.
function wait_for_everybody_in( circle )
{
	since = undefined;
	told = 0;
	while ( true )
	{
		wait 0.1;
		living = living_players();
		ready = 0;
		foreach ( player in living )
		{
			if ( Distance2D( player.origin, circle.origin ) <= circle.radius && Abs( player.origin[ 2 ] - circle.origin[ 2 ] ) < 100
				&& !( player laststand::player_is_in_laststand() ) )
			{
				ready++;
			}
		}
		if ( ready == 0 || ready < living.size )
		{
			since = undefined;
			if ( ready > 0 && GetTime() - told > 4000 )
			{
				told = GetTime();
				IPrintLnBold( "Waiting for everybody: " + ready + " of " + living.size + " in the circle" );
			}
			continue;
		}
		if ( !IsDefined( since ) )
		{
			since = GetTime();
			IPrintLnBold( "The door opens in " + READY_SECONDS + " seconds. There is no way back." );
		}
		if ( GetTime() - since >= READY_SECONDS * 1000 )
		{
			return;
		}
	}
}

function everybody_through()
{
	living = living_players();
	foreach ( player in living )
	{
		if ( player.origin[ 0 ] > BOSS_ROOM_EAST || player.origin[ 2 ] > BOSS_DEPTH )
		{
			return false;
		}
	}
	return living.size > 0;
}

// The leaves slide into the walls beside the door: way 1 opens, -1 shuts.
function move_door( way )
{
	leaves = GetEntArray( "boss_door", "targetname" );
	if ( leaves.size > 0 )
	{
		PlaySoundAtPosition( SOUND_DOOR, leaves[ 0 ].origin );
	}
	foreach ( leaf in leaves )
	{
		// script_int is how far this leaf slides to open: north is above zero.
		leaf MoveTo( leaf.origin + ( 0, Int( leaf.script_int ) * way, 0 ), DOOR_SECONDS, 0.5, 0.5 );
	}
	wait DOOR_SECONDS;
	foreach ( leaf in leaves )
	{
		if ( way > 0 )
		{
			leaf ConnectPaths();
		}
		else
		{
			leaf DisconnectPaths();
		}
	}
}

// ------------------------------------------------------------------------------------------------- the ammo table

function ammo_table()
{
	level endon( "end_game" );
	trigger = GetEnt( "ravine_ammo", "targetname" );
	trigger SetCursorHint( "HINT_NOICON" );
	trigger SetHintString( "Hold ^3[{+activate}]^7 to fill all your ammo [Cost: " + AMMO_COST + "]" );
	while ( true )
	{
		trigger waittill( "trigger", player );
		if ( player laststand::player_is_in_laststand() )
		{
			continue;
		}
		if ( !( player zm_score::can_player_purchase( AMMO_COST ) ) )
		{
			zm_utility::play_sound_at_pos( "no_purchase", trigger.origin );
			wait 0.5;
			continue;
		}
		player zm_score::minus_to_player_score( AMMO_COST );
		zm_utility::play_sound_at_pos( "purchase", trigger.origin );
		fill( player );
		wait 0.5;
	}
}

// As the stock max ammo power-up does it for each player (zm/_zm_powerup_full_ammo.gsc).
function fill( player )
{
	foreach ( weapon in player GetWeaponsList( true ) )
	{
		if ( zm_utility::is_hero_weapon( weapon ) )
		{
			continue;
		}
		if ( player HasWeapon( weapon ) )
		{
			player GiveMaxAmmo( weapon );
		}
	}
}
