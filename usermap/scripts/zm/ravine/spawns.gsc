// Chooses where each zombie appears. The stock game asks once per zombie; the area where a random living player stands answers.
// An area file adds its own rule: ravine_spawns::add_rule( "arena_zone", &my_rule );
// function my_rule( spots, player ) gets the open spawn points of all active zones and returns one, or undefined for no opinion.
// The spawn points are structs written by mapgen: targetname "<area>_zone_spawners", script_noteworthy "riser_location".
#using scripts\shared\array_shared;

#using scripts\zm\_zm_zonemgr;

#namespace ravine_spawns;

function main()
{
	level.zm_custom_spawn_location_selection = &choose;
}

function add_rule( zone, rule )
{
	if ( !IsDefined( level.ravine_spawn_rules ) )
	{
		level.ravine_spawn_rules = [];
	}
	level.ravine_spawn_rules[ zone ] = rule;
}

function choose( spots )
{
	player = some_living_player();
	if ( IsDefined( player ) && IsDefined( level.ravine_spawn_rules ) )
	{
		zone = player zm_zonemgr::get_player_zone();
		if ( IsDefined( zone ) && IsDefined( level.ravine_spawn_rules[ zone ] ) )
		{
			spot = [[ level.ravine_spawn_rules[ zone ] ]]( spots, player );
			if ( IsDefined( spot ) )
			{
				return spot;
			}
		}
	}
	return array::random( spots );
}

function some_living_player()
{
	living = [];
	foreach ( player in GetPlayers() )
	{
		if ( player.sessionstate == "playing" )
		{
			living[ living.size ] = player;
		}
	}
	if ( living.size == 0 )
	{
		return undefined;
	}
	return array::random( living );
}
