// The dark arena on each player's own machine: zombies that rise in it get teal eyes, those in the ravine keep the stock ones.
#using scripts\zm\_zm;

#using scripts\zm\ravine\flashlight;

#insert scripts\shared\shared.gsh;

// The same numbers as mapgen/parts.py, as in arena.gsc.
#define ARENA_WEST			2400
#define ARENA_EAST			6400
#define ARENA_SOUTH			-2000
#define ARENA_NORTH			2000
#define ARENA_FLOOR			-1800
#define ARENA_ROOF			-250
#define ARENA_MARGIN		32

#define FX_EYES				"ravine/zombie_eye"

#precache( "client_fx", FX_EYES );

#namespace ravine_arena;

function main()
{
	level._effect[ "ravine_eye" ] = FX_EYES;
	level.zombie_eyes_clientfield_cb_additional = &teal_eyes;
	ravine_flashlight::main();
}

// Called by the stock script right after it has lit a zombie's eyes. A zombie has risen by then, so where it stands tells.
function teal_eyes( localClientNum, oldVal, newVal, bNewEnt, bInitialSnap, fieldName, bWasTimeJump ) // self = the zombie
{
	if ( !newVal || self IsPlayer() || !in_arena( self.origin ) )
	{
		return;
	}
	self._eyeglow_fx_override = level._effect[ "ravine_eye" ];
	self zm::deleteZombieEyes( localClientNum );
	self zm::createZombieEyes( localClientNum );
	// The glow painted on the eyeballs has no teal, so it goes out and only our effect shows.
	self mapshaderconstant( localClientNum, 0, "scriptVector2", 0, zm::get_eyeball_off_luminance(), self zm::get_eyeball_color() );
}

function in_arena( origin )
{
	return origin[ 0 ] >= ARENA_WEST && origin[ 0 ] <= ARENA_EAST
		&& origin[ 1 ] >= ARENA_SOUTH && origin[ 1 ] <= ARENA_NORTH
		&& origin[ 2 ] >= ARENA_FLOOR - ARENA_MARGIN && origin[ 2 ] <= ARENA_ROOF;
}
