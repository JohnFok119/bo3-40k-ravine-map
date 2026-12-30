// The dark arena: four soul boxes, glowing blood where zombies fall, zombies rising from the ground, the gate to the library hall.
// The boxes stand on random spots and wake up one at a time in a random order. The blood is only a light to see by; what leads
// a player to the awake box is that more zombies rise on the way to it.
// The clearings, box spots, box solids, rise spots and the gate are written by mapgen (build_map.py and arena_things.py).
// The teal eyes are made on each player's own machine, see arena.csc.
// To test without zombies, call ravine_arena::fake_kill( origin ) once the level flag "descent_done" is set.
#using scripts\codescripts\struct;
#using scripts\shared\ai\zombie_utility;
#using scripts\shared\array_shared;
#using scripts\shared\flag_shared;
#using scripts\shared\util_shared;

#using scripts\zm\_zm_spawner;

#using scripts\zm\ravine\flashlight;
#using scripts\zm\ravine\spawns;

#define ARENA_BOXES			4
#define NEED_ONE_PLAYER		10
#define NEED_TWO_PLAYERS	13
#define NEED_THREE_PLAYERS	17
#define NEED_FOUR_PLAYERS	20
#define BOX_REACH			400
#define BOX_HEIGHT			100
#define BOX_ROOM			56 // a waking box turns solid only once nobody is this close, or they would be stuck in it

// The same numbers as mapgen/parts.py. The margin lets in a body that lies a little under the floor.
#define ARENA_WEST			2400
#define ARENA_EAST			6400
#define ARENA_SOUTH			-2000
#define ARENA_NORTH			2000
#define ARENA_FLOOR			-1800
#define ARENA_ROOF			-250
#define ARENA_MARGIN		32

#define ROUND_PAUSE			2

#define POOL_MOST			8  // each pool carries a light, and the game copes with only so many
#define POOL_LIFE			10 // the fade over the last 3 s is in fx/ravine/blood_pool.efx, which lasts this long
#define POOL_LIFT			1
#define TRACE_UP			40
#define TRACE_DOWN			200

#define RISE_NEAR			350  // never closer than this to any living player
#define RISE_FAR			1100 // nor further than this from the player the zombie is for
#define RISE_WAY_CHANCE		60   // of a hundred zombies, those that rise on the way to the awake box
#define RISE_AGAIN			3000 // ms before one spot is used again
#define RISE_HIDDEN_TRIES	3    // picks to find a spot the player cannot see
#define SIGHT_HEIGHT		120  // above the loose rocks, below the roof
#define EYE_HEIGHT			60
#define BODY_HEIGHT			40

#define GATE_DOWN			250
#define GATE_TIME			2

// Placeholders: the real box and sound are decided later with the owner.
#define MODEL_BOX_EMPTY		"p7_crate_wood_01_short"
#define MODEL_BOX_FILLING	"p7_crate_wood_01_short_open"
#define FX_BOX_AWAKE		"ravine/box_awake"
#define FX_BOX_FULL			"ravine/box_full"
#define FX_BLOOD			"ravine/blood_pool"
#define SOUND_BOX_FULL		"zmb_powerup_grabbed"

#precache( "model", MODEL_BOX_EMPTY );
#precache( "model", MODEL_BOX_FILLING );
#precache( "fx", FX_BOX_AWAKE );
#precache( "fx", FX_BOX_FULL );
#precache( "fx", FX_BLOOD );

#namespace ravine_arena;

function main()
{
	level flag::init( "dark_cleared" );
	// Another script owns this flag and may have made it already. Making it twice would reset it.
	if ( !level flag::exists( "descent_done" ) )
	{
		level flag::init( "descent_done" );
	}
	level._effect[ "arena_box_awake" ] = FX_BOX_AWAKE;
	level._effect[ "arena_box_full" ] = FX_BOX_FULL;
	level._effect[ "arena_blood" ] = FX_BLOOD;

	// Both have to be there before the first wait.
	ravine_spawns::add_rule( "arena_zone", &choose_riser );
	close_up();

	level endon( "end_game" );
	level flag::wait_till( "descent_done" );
	start_arena();
}

// The gate is shut and no box is there yet.
function close_up()
{
	foreach ( gate in GetEntArray( "library_gate", "targetname" ) )
	{
		gate DisconnectPaths();
	}
	foreach ( clip in GetEntArray( "arena_box_clip", "targetname" ) )
	{
		clip NotSolid();
		clip ConnectPaths();
	}
}

function start_arena()
{
	level.ravine_arena_clearings = [];
	foreach ( spot in struct::get_array( "arena_clearing", "targetname" ) )
	{
		level.ravine_arena_clearings[ spot.script_noteworthy ] = spot;
	}
	spots = [];
	foreach ( spot in struct::get_array( "arena_box", "targetname" ) )
	{
		spots[ spot.script_noteworthy ] = spot;
	}

	// Shuffled, so both the places and the order differ every game. Never the entrance or the gate.
	names = array::randomize( Array( "c1", "c2", "c3", "c4", "c5", "c6", "c7", "c8" ) );
	level.ravine_arena_boxes = [];
	for ( i = 0; i < ARENA_BOXES; i++ )
	{
		level.ravine_arena_boxes[ i ] = new_box( spots[ names[ i ] ] );
	}
	// The spots not picked have no box at all.
	for ( i = ARENA_BOXES; i < names.size; i++ )
	{
		clip = box_clip( names[ i ] );
		if ( IsDefined( clip ) )
		{
			clip Delete();
		}
	}
	level.ravine_arena_turn = 0;
	box_show_empty( box_awake() );
	level.ravine_arena_pools = [];

	// No zombies means no light, so the break between rounds is very short in here.
	level.ravine_arena_pause = level.zombie_vars[ "zombie_between_round_time" ];
	level.zombie_vars[ "zombie_between_round_time" ] = ROUND_PAUSE;

	zm_spawner::register_zombie_death_event_callback( &on_zombie_death );
	fetch_left_behind();
}

// Zombies still up in the ravine can never get down here, and they would hold up the round: they go back into the queue,
// so they rise in the arena at once.
function fetch_left_behind()
{
	foreach ( zombie in zombie_utility::get_round_enemy_array() )
	{
		if ( IsAlive( zombie ) && !in_arena( zombie.origin ) )
		{
			level.zombie_total++;
			if ( IsDefined( zombie.animname ) && zombie.animname == "zombie_dog" )
			{
				zombie util::stop_magic_bullet_shield(); // a dog that is still to appear has one
				zombie Kill(); // its stock script needs a death, and takes it away itself
				continue;
			}
			zombie zombie_utility::reset_attack_spot();
			zombie Delete();
		}
	}
}

function on_zombie_death( attacker )
{
	// The zombie may be deleted right after this, so take what is needed now.
	if ( IsDefined( self ) )
	{
		arena_kill( self.origin );
	}
}

function fake_kill( origin )
{
	arena_kill( origin );
}

function arena_kill( origin )
{
	if ( !IsDefined( level.ravine_arena_boxes ) || !in_arena( origin ) )
	{
		return;
	}
	fill_box( origin );
	blood_pool( origin );
}

function in_arena( origin )
{
	return origin[ 0 ] >= ARENA_WEST && origin[ 0 ] <= ARENA_EAST
		&& origin[ 1 ] >= ARENA_SOUTH && origin[ 1 ] <= ARENA_NORTH
		&& origin[ 2 ] >= ARENA_FLOOR - ARENA_MARGIN && origin[ 2 ] <= ARENA_ROOF;
}

// ------------------------------------------------------------------------------------------------- soul boxes

function new_box( spot )
{
	box = SpawnStruct();
	box.name = spot.script_noteworthy;
	box.origin = spot.origin;
	box.angles = spot.angles;
	box.kills = 0;
	return box;
}

function box_clip( name )
{
	foreach ( clip in GetEntArray( "arena_box_clip", "targetname" ) )
	{
		if ( clip.script_noteworthy == name )
		{
			return clip;
		}
	}
	return undefined;
}

// The one box that takes kills now. Undefined once all are full.
function box_awake()
{
	return level.ravine_arena_boxes[ level.ravine_arena_turn ];
}

function fill_box( origin )
{
	box = box_awake();
	if ( !IsDefined( box ) || Abs( origin[ 2 ] - box.origin[ 2 ] ) > BOX_HEIGHT || Distance2D( origin, box.origin ) > BOX_REACH )
	{
		return;
	}

	// Fixed by the players connected at the first kill, so a box never changes its mind half way.
	if ( !IsDefined( box.need ) )
	{
		box.need = kills_needed( GetPlayers().size );
	}
	box.kills++;
	if ( box.kills < box.need )
	{
		box_show_progress( box );
		return;
	}

	box_show_full( box );
	PlaySoundAtPosition( SOUND_BOX_FULL, box.origin );
	level.ravine_arena_turn++;
	if ( IsDefined( box_awake() ) )
	{
		box_show_empty( box_awake() );
	}
	else
	{
		clear_arena();
	}
}

function kills_needed( players )
{
	if ( players <= 1 )
	{
		return NEED_ONE_PLAYER;
	}
	if ( players == 2 )
	{
		return NEED_TWO_PLAYERS;
	}
	if ( players == 3 )
	{
		return NEED_THREE_PLAYERS;
	}
	return NEED_FOUR_PLAYERS;
}

function clear_arena()
{
	level.zombie_vars[ "zombie_between_round_time" ] = level.ravine_arena_pause;
	level flag::set( "dark_cleared" );
	foreach ( gate in GetEntArray( "library_gate", "targetname" ) )
	{
		gate thread open_gate();
	}
}

function open_gate()
{
	self NotSolid();
	self ConnectPaths();
	self MoveTo( self.origin - ( 0, 0, GATE_DOWN ), GATE_TIME );
	self waittill( "movedone" );
	self Delete();
}

// PLACEHOLDER look: only these three functions change when the real boxes are decided.

function box_show_empty( box )
{
	box.model = Spawn( "script_model", box.origin );
	box.model.angles = box.angles;
	box.model SetModel( MODEL_BOX_EMPTY );
	box.glow = show_fx( "arena_box_awake", box.origin );
	level thread make_solid( box );
}

function box_show_progress( box ) // box.kills of box.need
{
	box.model SetModel( MODEL_BOX_FILLING );
}

function box_show_full( box )
{
	box.model SetModel( MODEL_BOX_FILLING );
	box.glow Delete();
	box.glow = show_fx( "arena_box_full", box.origin );
}

function make_solid( box )
{
	level endon( "end_game" );
	clip = box_clip( box.name );
	if ( !IsDefined( clip ) )
	{
		return;
	}
	while ( somebody_near( box.origin, BOX_ROOM ) )
	{
		wait 0.25;
	}
	clip Solid();
	clip DisconnectPaths();
}

// A player, a zombie or a dog.
function somebody_near( origin, reach )
{
	foreach ( player in GetPlayers() )
	{
		if ( player.sessionstate == "playing" && beside( player.origin, origin, reach ) )
		{
			return true;
		}
	}
	foreach ( zombie in GetAITeamArray( level.zombie_team ) )
	{
		if ( IsAlive( zombie ) && beside( zombie.origin, origin, reach ) )
		{
			return true;
		}
	}
	return false;
}

function beside( one, other, reach )
{
	return Distance2D( one, other ) < reach && Abs( one[ 2 ] - other[ 2 ] ) < BOX_HEIGHT;
}

// ------------------------------------------------------------------------------------------------- where zombies rise

// The rule for ravine_spawns: a spot around the player, not right next to anyone, often on the way to the awake box.
function choose_riser( spots, player )
{
	living = [];
	foreach ( someone in GetPlayers() )
	{
		if ( someone.sessionstate == "playing" )
		{
			living[ living.size ] = someone;
		}
	}

	ring = [];	// around the player and clear of everybody
	fair = [];	// clear of everybody
	best = undefined; // the spot furthest from whoever is nearest to it
	most = 0;
	foreach ( spot in spots )
	{
		if ( !IsDefined( spot.targetname ) || spot.targetname != "arena_zone_spawners" || spot.script_noteworthy != "riser_location" )
		{
			continue;
		}
		near = nearest_apart( spot.origin, living );
		if ( !IsDefined( best ) || near > most )
		{
			best = spot;
			most = near;
		}
		if ( near < RISE_NEAR || ( IsDefined( spot.ravine_used ) && GetTime() - spot.ravine_used < RISE_AGAIN ) )
		{
			continue;
		}
		fair[ fair.size ] = spot;
		if ( Distance2D( spot.origin, player.origin ) <= RISE_FAR )
		{
			ring[ ring.size ] = spot;
		}
	}
	if ( ring.size == 0 )
	{
		ring = fair;
	}
	if ( ring.size == 0 )
	{
		return best; // undefined only if there is no rise spot at all
	}

	if ( IsDefined( level.ravine_arena_boxes ) && RandomInt( 100 ) < RISE_WAY_CHANCE )
	{
		to_go = walk_distances();
		mine = walk_from( player.origin, seen_from( player.origin ), to_go );
		ahead = [];
		foreach ( spot in ring )
		{
			if ( !IsDefined( spot.ravine_sees ) )
			{
				spot.ravine_sees = seen_from( spot.origin );
			}
			if ( walk_from( spot.origin, spot.ravine_sees, to_go ) < mine )
			{
				ahead[ ahead.size ] = spot;
			}
		}
		if ( ahead.size > 0 )
		{
			ring = ahead;
		}
	}

	spot = array::random( ring );
	for ( i = 1; i < RISE_HIDDEN_TRIES; i++ )
	{
		if ( !BulletTracePassed( player.origin + ( 0, 0, EYE_HEIGHT ), spot.origin + ( 0, 0, BODY_HEIGHT ), false, undefined ) )
		{
			break;
		}
		spot = array::random( ring );
	}
	spot.ravine_used = GetTime();
	return spot;
}

function nearest_apart( origin, players )
{
	least = 100000;
	foreach ( player in players )
	{
		apart = Distance2D( origin, player.origin );
		if ( apart < least )
		{
			least = apart;
		}
	}
	return least;
}

// The clearings in a straight, open line from a point; in a corner that sees none, the nearest one.
function seen_from( origin )
{
	eye = ( origin[ 0 ], origin[ 1 ], ARENA_FLOOR + SIGHT_HEIGHT );
	seen = [];
	nearest = undefined;
	least = undefined;
	foreach ( name, spot in level.ravine_arena_clearings )
	{
		apart = Distance2D( origin, spot.origin );
		if ( !IsDefined( least ) || apart < least )
		{
			least = apart;
			nearest = name;
		}
		if ( BulletTracePassed( eye, ( spot.origin[ 0 ], spot.origin[ 1 ], ARENA_FLOOR + SIGHT_HEIGHT ), false, undefined ) )
		{
			seen[ seen.size ] = name;
		}
	}
	if ( seen.size == 0 )
	{
		seen[ 0 ] = nearest;
	}
	return seen;
}

// How far a point is from the awake box or the gate, walking by way of a clearing it sees.
function walk_from( origin, seen, to_go )
{
	least = 100000;
	foreach ( name in seen )
	{
		if ( IsDefined( to_go[ name ] ) && Distance2D( origin, level.ravine_arena_clearings[ name ].origin ) + to_go[ name ] < least )
		{
			least = Distance2D( origin, level.ravine_arena_clearings[ name ].origin ) + to_go[ name ];
		}
	}
	return least;
}

// How far each clearing is, walking along the paths, from the clearing of the awake box, or from the gate once all are full.
function walk_distances()
{
	to_go = [];
	box = box_awake();
	to_go[ ( IsDefined( box ) ? box.name : "gate" ) ] = 0;

	shorter = true;
	while ( shorter )
	{
		shorter = false;
		foreach ( name, spot in level.ravine_arena_clearings )
		{
			foreach ( way in StrTok( spot.script_string, " " ) )
			{
				if ( IsDefined( to_go[ way ] ) )
				{
					through = Distance( spot.origin, level.ravine_arena_clearings[ way ].origin ) + to_go[ way ];
					if ( !IsDefined( to_go[ name ] ) || through < to_go[ name ] )
					{
						to_go[ name ] = through;
						shorter = true;
					}
				}
			}
		}
	}
	return to_go;
}

// ------------------------------------------------------------------------------------------------- blood

// A ragged splash of glowing blood where the zombie fell. It lights the floor and legs near it, nothing more.
function blood_pool( origin )
{
	pool = SpawnStruct();
	pool.glow = show_fx( "arena_blood", floor_below( origin ) + ( 0, 0, POOL_LIFT ) );

	level.ravine_arena_pools[ level.ravine_arena_pools.size ] = pool;
	pool thread fade_pool();
	if ( level.ravine_arena_pools.size > POOL_MOST )
	{
		remove_pool( level.ravine_arena_pools[ 0 ] );
	}
}

function fade_pool()
{
	level endon( "end_game" );
	self endon( "removed" );
	wait POOL_LIFE;
	remove_pool( self );
}

function remove_pool( pool )
{
	if ( IsDefined( pool.glow ) )
	{
		pool.glow Delete();
	}
	ArrayRemoveValue( level.ravine_arena_pools, pool );
	pool notify( "removed" ); // last: it ends the thread that may be running this
}

function floor_below( point )
{
	trace = BulletTrace( point + ( 0, 0, TRACE_UP ), point - ( 0, 0, TRACE_DOWN ), false, undefined );
	if ( trace[ "fraction" ] < 1 )
	{
		return trace[ "position" ];
	}
	return point;
}

// An effect that stays until its entity is deleted. Forward points up, so a splash lies flat and offsets go upwards.
function show_fx( name, origin )
{
	effect = SpawnFx( level._effect[ name ], origin, ( 0, 0, 1 ), ( 1, 0, 0 ) );
	TriggerFx( effect );
	return effect;
}
