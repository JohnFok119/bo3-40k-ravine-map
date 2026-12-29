// Chooses where each zombie appears. The stock game asks once per zombie; the area where a random living player stands answers.
// Players in an area without a rule (the drop, the hall) are left out, and without any rule it is a spot well away from everybody.
// An area file adds its own rule: ravine_spawns::add_rule( "arena_zone", &my_rule );
// function my_rule( spots, player ) gets the open spawn points of all active zones and returns one, or undefined for no opinion.
// The spawn points are structs written by mapgen: targetname "<area>_zone_spawners", script_noteworthy "riser_location".
#using scripts\shared\array_shared;

#using scripts\zm\_zm_zonemgr;

#define NEVER_WITHIN	350 // as in arena.gsc and rounds.gsc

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
	living = [];
	ruled = []; // those who stand in an area with a rule
	foreach ( player in GetPlayers() )
	{
		if ( player.sessionstate != "playing" )
		{
			continue;
		}
		living[ living.size ] = player;
		if ( IsDefined( rule_for( player ) ) )
		{
			ruled[ ruled.size ] = player;
		}
	}
	if ( ruled.size > 0 )
	{
		spot = by_rule( spots, array::random( ruled ) );
		if ( IsDefined( spot ) )
		{
			return spot;
		}
	}
	return away_from( spots, living );
}

function by_rule( spots, player )
{
	return [[ rule_for( player ) ]]( spots, player );
}

// The same, for an enemy that hunts this one player. Used for the dogs.
function choose_for( spots, player )
{
	if ( IsDefined( player ) && IsDefined( rule_for( player ) ) )
	{
		spot = by_rule( spots, player );
		if ( IsDefined( spot ) )
		{
			return spot;
		}
	}
	return choose( spots );
}

function rule_for( player )
{
	zone = player zm_zonemgr::get_player_zone();
	if ( !IsDefined( zone ) || !IsDefined( level.ravine_spawn_rules ) )
	{
		return undefined;
	}
	return level.ravine_spawn_rules[ zone ];
}

// A random spot that is not right next to anyone, or the furthest one if there is none.
function away_from( spots, players )
{
	fair = [];
	furthest = undefined;
	most = -1;
	foreach ( spot in spots )
	{
		least = 1000000;
		foreach ( player in players )
		{
			apart = Distance( spot.origin, player.origin );
			if ( apart < least )
			{
				least = apart;
			}
		}
		if ( least >= NEVER_WITHIN )
		{
			fair[ fair.size ] = spot;
		}
		if ( least > most )
		{
			most = least;
			furthest = spot;
		}
	}
	return ( fair.size > 0 ? array::random( fair ) : furthest );
}
