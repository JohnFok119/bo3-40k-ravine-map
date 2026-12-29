// The dark arena: four soul boxes, blood that points the way to them, and the gate to the library hall.
// The clearings and the paths between them are structs written by mapgen/build_map.py.
// To test without zombies, call ravine_arena::fake_kill( origin ) once the level flag "descent_done" is set.
#using scripts\codescripts\struct;
#using scripts\shared\array_shared;
#using scripts\shared\flag_shared;

#using scripts\zm\_zm_spawner;

#define ARENA_BOXES			4
#define NEED_ONE_PLAYER		10
#define NEED_TWO_PLAYERS	13
#define NEED_THREE_PLAYERS	17
#define NEED_FOUR_PLAYERS	20
#define BOX_REACH			400
#define BOX_HEIGHT			100

// The same numbers as mapgen/parts.py. The margin lets in a body that lies a little under the floor.
#define ARENA_WEST			2400
#define ARENA_EAST			6400
#define ARENA_SOUTH			-2000
#define ARENA_NORTH			2000
#define ARENA_FLOOR			-1500
#define ARENA_ROOF			-900
#define ARENA_MARGIN		32

#define ROUND_PAUSE			2

#define POOL_MOST			8
#define POOL_LIFE			10
#define MARK_COUNT			4
#define MARK_REACH			200
#define MARK_LIFT			4
#define TRACE_UP			40
#define SIGHT_HEIGHT		120 // above the loose rocks, below the roof
#define TRACE_DOWN			200

// Placeholders: the real look and sound are decided later with the owner.
#define MODEL_BOX_EMPTY		"p7_crate_wood_01_short"
#define MODEL_BOX_FILLING	"p7_crate_wood_01_short_open"
#define FX_BOX_FULL			"zombie/fx_powerup_on_green_zmb"
#define FX_BLOOD			"light/fx_glow_blink_red_5"
#define FX_BLOOD_LIGHT		"light/fx_light_candle_zod"
#define SOUND_BOX_FULL		"zmb_powerup_grabbed"
#define BOX_GLOW_LIFT		40

#precache( "model", MODEL_BOX_EMPTY );
#precache( "model", MODEL_BOX_FILLING );
#precache( "fx", FX_BOX_FULL );
#precache( "fx", FX_BLOOD );
#precache( "fx", FX_BLOOD_LIGHT );

#namespace ravine_arena;

function main()
{
	level flag::init( "dark_cleared" );
	// Another script owns this flag and may have made it already. Making it twice would reset it.
	if ( !level flag::exists( "descent_done" ) )
	{
		level flag::init( "descent_done" );
	}
	level._effect[ "arena_box_full" ] = FX_BOX_FULL;
	level._effect[ "arena_blood" ] = FX_BLOOD;
	level._effect[ "arena_blood_light" ] = FX_BLOOD_LIGHT;

	level endon( "end_game" );
	level flag::wait_till( "descent_done" );
	start_arena();
}

function start_arena()
{
	level.ravine_arena_clearings = [];
	foreach ( spot in struct::get_array( "arena_clearing", "targetname" ) )
	{
		level.ravine_arena_clearings[ spot.script_noteworthy ] = spot;
	}

	// Never the entrance or the gate.
	names = array::randomize( Array( "c1", "c2", "c3", "c4", "c5", "c6", "c7", "c8" ) );
	level.ravine_arena_boxes = [];
	for ( i = 0; i < ARENA_BOXES; i++ )
	{
		level.ravine_arena_boxes[ names[ i ] ] = new_box( level.ravine_arena_clearings[ names[ i ] ].origin );
	}
	level.ravine_arena_pools = [];

	// No zombies means no light, so the break between rounds is very short in here.
	level.ravine_arena_pause = level.zombie_vars[ "zombie_between_round_time" ];
	level.zombie_vars[ "zombie_between_round_time" ] = ROUND_PAUSE;

	zm_spawner::register_zombie_death_event_callback( &on_zombie_death );
}

function on_zombie_death( attacker )
{
	// The zombie may be deleted right after this, so take what is needed now.
	arena_kill( self.origin );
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
	// Fill first, so the blood of the kill that fills a box already points to the next one.
	fill_box( origin );
	blood_trail( origin, next_step( origin ) );
}

function in_arena( origin )
{
	return origin[ 0 ] >= ARENA_WEST && origin[ 0 ] <= ARENA_EAST
		&& origin[ 1 ] >= ARENA_SOUTH && origin[ 1 ] <= ARENA_NORTH
		&& origin[ 2 ] >= ARENA_FLOOR - ARENA_MARGIN && origin[ 2 ] <= ARENA_ROOF;
}

// ------------------------------------------------------------------------------------------------- soul boxes

function new_box( origin )
{
	box = SpawnStruct();
	box.origin = origin;
	box.kills = 0;
	box.full = false;
	box_show_empty( box );
	return box;
}

function fill_box( origin )
{
	nearest = undefined;
	best = BOX_REACH * BOX_REACH;
	foreach ( box in level.ravine_arena_boxes )
	{
		if ( !box.full && Abs( origin[ 2 ] - box.origin[ 2 ] ) <= BOX_HEIGHT && Distance2DSquared( origin, box.origin ) <= best )
		{
			nearest = box;
			best = Distance2DSquared( origin, box.origin );
		}
	}
	if ( !IsDefined( nearest ) )
	{
		return;
	}

	// Fixed by the players connected at the first kill, so a box never changes its mind half way.
	if ( !IsDefined( nearest.need ) )
	{
		nearest.need = kills_needed( GetPlayers().size );
	}
	nearest.kills++;
	if ( nearest.kills < nearest.need )
	{
		box_show_progress( nearest );
		return;
	}

	nearest.full = true;
	box_show_full( nearest );
	PlaySoundAtPosition( SOUND_BOX_FULL, nearest.origin );
	if ( all_full() )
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

function all_full()
{
	foreach ( box in level.ravine_arena_boxes )
	{
		if ( !box.full )
		{
			return false;
		}
	}
	return true;
}

function clear_arena()
{
	level.zombie_vars[ "zombie_between_round_time" ] = level.ravine_arena_pause;
	level flag::set( "dark_cleared" );
	foreach ( gate in GetEntArray( "library_gate", "targetname" ) )
	{
		gate ConnectPaths();
		gate NotSolid();
		gate Hide();
		gate Delete();
	}
}

// PLACEHOLDER look: only these three functions change when the real boxes are decided.

function box_show_empty( box )
{
	box.model = Spawn( "script_model", box.origin );
	box.model SetModel( MODEL_BOX_EMPTY );
}

function box_show_progress( box ) // box.kills of box.need
{
	box.model SetModel( MODEL_BOX_FILLING );
}

function box_show_full( box )
{
	box.model SetModel( MODEL_BOX_FILLING );
	box.glow = show_fx( "arena_box_full", box.origin + ( 0, 0, BOX_GLOW_LIFT ) );
}

// ------------------------------------------------------------------------------------------------- the way

// The point the blood aims at: of all clearings in a straight, open line from here, the one on the shortest walk to a box
// that still wants kills, or to the gate. Looking for an open line keeps the blood from pointing into rock.
function next_step( origin )
{
	to_go = walk_distances();
	eye = ( origin[ 0 ], origin[ 1 ], ARENA_FLOOR + SIGHT_HEIGHT );
	best = undefined;
	least = undefined;
	foreach ( name, spot in level.ravine_arena_clearings )
	{
		if ( !IsDefined( to_go[ name ] ) )
		{
			continue;
		}
		apart = Distance2D( origin, spot.origin );
		// Already there, so its middle is no direction to go.
		if ( apart < MARK_REACH && to_go[ name ] > 0 )
		{
			continue;
		}
		if ( ( !IsDefined( least ) || apart + to_go[ name ] < least )
			&& BulletTracePassed( eye, ( spot.origin[ 0 ], spot.origin[ 1 ], ARENA_FLOOR + SIGHT_HEIGHT ), false, undefined ) )
		{
			least = apart + to_go[ name ];
			best = name;
		}
	}
	if ( !IsDefined( best ) ) // in a corner that sees no middle
	{
		best = nearest_clearing( origin );
	}
	return level.ravine_arena_clearings[ best ].origin;
}

function nearest_clearing( origin )
{
	nearest = undefined;
	least = undefined;
	foreach ( name, spot in level.ravine_arena_clearings )
	{
		apart = DistanceSquared( origin, spot.origin );
		if ( !IsDefined( least ) || apart < least )
		{
			least = apart;
			nearest = name;
		}
	}
	return nearest;
}

// How far each clearing is, walking along the paths, from the nearest place the blood should lead to.
function walk_distances()
{
	to_go = [];
	foreach ( name, box in level.ravine_arena_boxes )
	{
		if ( !box.full )
		{
			to_go[ name ] = 0;
		}
	}
	if ( to_go.size == 0 )
	{
		to_go[ "gate" ] = 0;
	}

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

// PLACEHOLDER look: a glow with a light at the body, then small glows on the floor towards target.
function blood_trail( origin, target )
{
	pool = SpawnStruct();
	body = floor_below( origin ) + ( 0, 0, MARK_LIFT );
	pool.marks = [];
	pool.marks[ 0 ] = show_fx( "arena_blood_light", body );
	pool.marks[ 1 ] = show_fx( "arena_blood", body );

	way = ( target[ 0 ] - origin[ 0 ], target[ 1 ] - origin[ 1 ], 0 );
	reach = Length( way );
	if ( reach > MARK_REACH )
	{
		reach = MARK_REACH;
	}
	step = VectorNormalize( way ) * ( reach / MARK_COUNT );
	for ( i = 1; i <= MARK_COUNT; i++ )
	{
		pool.marks[ pool.marks.size ] = show_fx( "arena_blood", floor_below( origin + step * i ) + ( 0, 0, MARK_LIFT ) );
	}

	level.ravine_arena_pools[ level.ravine_arena_pools.size ] = pool;
	pool thread fade_pool();
	// Each pool carries a light, and the game copes with only so many.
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
	foreach ( mark in pool.marks )
	{
		if ( IsDefined( mark ) )
		{
			mark Delete();
		}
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

// An effect that stays until its entity is deleted.
function show_fx( name, origin )
{
	effect = SpawnFx( level._effect[ name ], origin );
	TriggerFx( effect );
	return effect;
}
