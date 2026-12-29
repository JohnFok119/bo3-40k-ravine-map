// What ties the areas together: where dead players come back, the teleporter, and when no zombies come.
// Respawns: beside the living player who has got furthest, so nobody comes back behind a step that only goes one way.
// Teleporter: two pads, one by the landing zone and one in the dark arena, for one player at a time once the arena is cleared.
#using scripts\codescripts\struct;
#using scripts\shared\flag_shared;
#using scripts\shared\laststand_shared;

#insert scripts\shared\shared.gsh;

#using scripts\zm\_zm_zonemgr;

// Numbers to change after playing.
#define PAD_SECONDS			2 // standing this long on a pad takes you to the other one
#define PAD_REACH			60
#define SOUND_TELEPORT		"zmb_powerup_grabbed" // PLACEHOLDER, chosen with the sound (ravine-C10)
#define FX_PAD				"ravine/box_full"
#define RESPAWN_APART		44

#precache( "fx", FX_PAD );

#namespace ravine_journey;

function main()
{
	level._effect[ "ravine_pad" ] = FX_PAD;
	level.check_valid_spawn_override = &respawn_spot;
	level thread teleporter();
	level thread pause_spawns();
}

// ------------------------------------------------------------------------------------------------- respawns

// How far an area lies along the way: 0 for the landing zone.
function area_number( zone )
{
	foreach ( i, spot in level.ravine_places )
	{
		if ( IsDefined( zone ) && spot.script_noteworthy + "_zone" == zone )
		{
			return i;
		}
	}
	return undefined;
}

function places()
{
	if ( !IsDefined( level.ravine_places ) )
	{
		level.ravine_places = [];
		foreach ( spot in struct::get_array( "ravine_jump", "targetname" ) )
		{
			level.ravine_places[ Int( spot.script_int ) ] = spot;
		}
	}
	return level.ravine_places;
}

// Called by the stock script for each player who comes back at the start of a round. Undefined leaves it to the stock rule.
function respawn_spot( player )
{
	places();
	furthest = undefined;
	foreach ( other in GetPlayers() )
	{
		if ( other == player || other.sessionstate != "playing" )
		{
			continue;
		}
		here = area_number( other zm_zonemgr::get_player_zone() );
		if ( IsDefined( here ) && ( !IsDefined( furthest ) || here > furthest ) )
		{
			furthest = here;
		}
	}
	if ( !IsDefined( furthest ) )
	{
		return undefined;
	}
	place = level.ravine_places[ furthest ];
	// The drop's own place is its top floor, so a player who comes back there does the wall-run like everybody else.
	spot = SpawnStruct();
	side = ( player GetEntityNumber() % 4 ) - 1.5;
	right = AnglesToRight( place.angles );
	spot.origin = place.origin + right * side * RESPAWN_APART;
	spot.angles = place.angles;
	return spot;
}

// ------------------------------------------------------------------------------------------------- teleporter

function teleporter()
{
	level endon( "end_game" );
	level flag::wait_till( "initial_blackscreen_passed" );
	level flag::wait_till( "dark_cleared" );
	pads = struct::get_array( "ravine_pad", "targetname" );
	foreach ( pad in pads )
	{
		pad.glow = SpawnFx( level._effect[ "ravine_pad" ], pad.origin + ( 0, 0, 12 ) );
		TriggerFx( pad.glow );
	}
	while ( true )
	{
		wait 0.1;
		foreach ( player in GetPlayers() )
		{
			on = undefined;
			if ( player.sessionstate == "playing" && !( player laststand::player_is_in_laststand() ) )
			{
				foreach ( pad in pads )
				{
					if ( Distance( player.origin, pad.origin ) < PAD_REACH )
					{
						on = pad;
					}
				}
			}
			if ( !IsDefined( on ) )
			{
				player.ravine_pad_since = undefined;
				player.ravine_pad_used = false; // has to step off before the pad works again
				continue;
			}
			if ( IS_TRUE( player.ravine_pad_used ) )
			{
				continue;
			}
			if ( !IsDefined( player.ravine_pad_since ) )
			{
				player.ravine_pad_since = GetTime();
			}
			if ( GetTime() - player.ravine_pad_since >= PAD_SECONDS * 1000 )
			{
				player.ravine_pad_used = true;
				player.ravine_pad_since = undefined;
				player send_to( ( pads[ 0 ] == on ? pads[ 1 ] : pads[ 0 ] ) );
			}
		}
	}
}

function send_to( pad )
{
	PlaySoundAtPosition( SOUND_TELEPORT, self.origin );
	self SetVelocity( ( 0, 0, 0 ) );
	self SetOrigin( pad.origin + ( 0, 0, 8 ) );
	self SetPlayerAngles( pad.angles );
	PlaySoundAtPosition( SOUND_TELEPORT, pad.origin );
}

// ------------------------------------------------------------------------------------------------- no zombies

// None while all living players are in the hall, or they could shoot them through its gate for ever, and none from the moment
// the boss door opens. The drop has its own pause in drop.gsc. Like that one, this only gives back what it took.
function pause_spawns()
{
	level endon( "end_game" );
	level flag::wait_till( "initial_blackscreen_passed" );
	paused = false;
	while ( true )
	{
		wait 0.25;
		quiet = level flag::get( "boss_started" ) || everybody_in( "hall_zone" );
		if ( quiet && level flag::get( "spawn_zombies" ) )
		{
			level flag::clear( "spawn_zombies" );
			paused = true;
		}
		else if ( !quiet && paused )
		{
			level flag::set( "spawn_zombies" );
			paused = false;
		}
	}
}

function everybody_in( zone )
{
	living = 0;
	foreach ( player in GetPlayers() )
	{
		if ( player.sessionstate != "playing" )
		{
			continue;
		}
		living++;
		here = player zm_zonemgr::get_player_zone();
		if ( !IsDefined( here ) || here != zone )
		{
			return false;
		}
	}
	return living > 0;
}
