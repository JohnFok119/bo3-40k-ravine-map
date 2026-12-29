// Dog rounds: every fifth round, with the stock game's dogs, their number, health, sounds and the max ammo at the end
// (zm/_zm_ai_dogs.gsc). Ours is only when they come, and that they appear by the same rules as the zombies (ravine/spawns.gsc).
// The dog the game copies is in the map, written by mapgen/rounds.py.
#using scripts\shared\array_shared;
#using scripts\shared\flag_shared;
#using scripts\shared\util_shared;

#insert scripts\shared\shared.gsh;

#using scripts\zm\_zm_ai_dogs;
#using scripts\zm\_zm_utility;

#using scripts\zm\ravine\spawns;

#define DOG_ROUND_EVERY		5
#define FLOOR_ONLY			100 // above the ravine floor: the shelves zombies climb down from, which no dog can
#define UPSTAIRS			-100 // the ravine is above this, the arena and the hall below
#define ZONES_TIME			2000 // ms; the game needs a second to see that a player has come into another area

#namespace ravine_dogs;

// Before zm_usermap::main(), which starts the dog rounds.
function main()
{
	level.dog_rounds_allowed = 1;
	level.dog_round_track_override = &count_rounds;
	level.dog_spawn_func = &choose_spot;
	level.custom_dog_target_validity_check = &hunt_someone_near;
}

// The stock dog_round_tracker, but not at random: 5, 10, 15 and so on.
function count_rounds()
{
	level.dog_round_count = 1;
	usual_spawns = level.round_spawn_func;
	usual_wait = level.round_wait_func;
	while ( true )
	{
		level waittill( "between_round_over" ); // level.round_number is the round about to start
		if ( level flag::get( "dog_round" ) )
		{
			zm_ai_dogs::dog_round_stop();
			level.round_spawn_func = usual_spawns;
			level.round_wait_func = usual_wait;
			level.dog_round_count++;
		}
		if ( level.round_number % DOG_ROUND_EVERY == 0 )
		{
			level.sndMusicSpecialRound = true;
			usual_spawns = level.round_spawn_func;
			usual_wait = level.round_wait_func;
			zm_ai_dogs::dog_round_start();
			level.round_spawn_func = &zm_ai_dogs::dog_round_spawning;
			level.round_wait_func = &zm_ai_dogs::dog_round_wait_func;
		}
	}
}

// The stock loop asks for a place some seconds after it has looked whether zombies may come at all (drop.gsc and journey.gsc stop
// them for a while), so this looks again and holds the dog back until they may and there is a place.
function choose_spot( spawners, hunted )
{
	began = GetTime();
	while ( true )
	{
		level flag::wait_till( "spawn_zombies" );
		spots = floor_spots();
		here = [];
		if ( IsDefined( hunted ) )
		{
			foreach ( spot in spots )
			{
				if ( same_half( spot, hunted ) )
				{
					here[ here.size ] = spot;
				}
			}
		}
		if ( here.size > 0 )
		{
			return ravine_spawns::choose_for( here, hunted );
		}
		if ( spots.size > 0 && GetTime() - began > ZONES_TIME )
		{
			return ravine_spawns::choose( spots );
		}
		wait 0.25;
	}
}

// Stock dogs hunt one player to the end, even one they cannot get to: in the drop, behind the library gate, or up in the ravine
// while the dog is down in the arena. Called for every dog five times a second; such a dog turns to somebody it can reach.
function hunt_someone_near() // self = the dog
{
	if ( IsDefined( self.favoriteenemy ) && self can_reach( self.favoriteenemy ) )
	{
		return;
	}
	near = [];
	foreach ( player in GetPlayers() )
	{
		if ( self can_reach( player ) )
		{
			near[ near.size ] = player;
		}
	}
	if ( near.size > 0 )
	{
		self.favoriteenemy = array::random( near );
	}
}

// The areas zombies come out in are those with a rule in ravine/spawns.gsc. The drop and the hall have none.
function can_reach( player ) // self = the dog
{
	return zm_utility::is_player_valid( player ) && same_half( self, player ) && IsDefined( ravine_spawns::rule_for( player ) );
}

function same_half( one, other )
{
	return ( one.origin[ 2 ] > UPSTAIRS ) == ( other.origin[ 2 ] > UPSTAIRS );
}

function floor_spots()
{
	spots = [];
	foreach ( spot in level.zm_loc_types[ "zombie_location" ] )
	{
		if ( spot.origin[ 2 ] < FLOOR_ONLY )
		{
			spots[ spots.size ] = spot;
		}
	}
	return spots;
}
