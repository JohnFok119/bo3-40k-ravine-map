// Dog rounds: every fifth round, with the stock game's dogs, their number, health, sounds and the max ammo at the end
// (zm/_zm_ai_dogs.gsc). Ours is only when they come, and that they appear by the same rules as the zombies (ravine/spawns.gsc).
// The dog the game copies is in the map, written by mapgen/rounds.py.
#using scripts\shared\flag_shared;
#using scripts\shared\util_shared;

#insert scripts\shared\shared.gsh;

#using scripts\zm\_zm_ai_dogs;

#using scripts\zm\ravine\spawns;

#define DOG_ROUND_EVERY		5
#define FLOOR_ONLY			100 // above the ravine floor: the shelves zombies climb down from, which no dog can

#namespace ravine_dogs;

// Before zm_usermap::main(), which starts the dog rounds.
function main()
{
	level.dog_rounds_allowed = 1;
	level.dog_round_track_override = &count_rounds;
	level.dog_spawn_func = &choose_spot;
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

function choose_spot( spawners, hunted )
{
	spots = [];
	foreach ( spot in level.zm_loc_types[ "zombie_location" ] )
	{
		if ( spot.origin[ 2 ] < FLOOR_ONLY )
		{
			spots[ spots.size ] = spot;
		}
	}
	return ravine_spawns::choose_for( spots, hunted );
}
