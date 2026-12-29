// Developer helpers. The spots come from mapgen/layout.py. To leave them out, drop the ravine_dev line in zm_ravine.gsc.
//   hold Use, tap Melee     jump to the next area
// For tools/play.py, which presses the keys. The game ignores made-up settings on its command line, and the linker drops
// developer blocks (slash-hash), so neither can switch these on.
//   hold Use, Reload and Jump       steer the player along the walk while play.py holds the forward key
//   hold Use, Reload and Tactical   show each picture spot in turn
#using scripts\codescripts\struct;
#using scripts\shared\ai\zombie_utility;
#using scripts\shared\callbacks_shared;
#using scripts\shared\flag_shared;

#insert scripts\shared\shared.gsh;

#using scripts\zm\_zm_zonemgr;

#using scripts\zm\ravine\arena;
#using scripts\zm\ravine\rounds;

#namespace ravine_dev;

function main()
{
	level.ravine_jumps = in_order( "ravine_jump" );
	callback::on_spawned( &on_spawned );
}

function on_spawned()
{
	self endon( "disconnect" );
	self notify( "ravine_dev" );
	self endon( "ravine_dev" );

	level flag::wait_till( "initial_blackscreen_passed" );
	self thread announce_areas();
	IPrintLn( "Hold [{+activate}] and tap [{+melee}]: next area" );
	self thread wait_for_test();

	while ( true )
	{
		if ( self UseButtonPressed() && self MeleeButtonPressed() )
		{
			self jump_to( next_area( self zm_zonemgr::get_player_zone() ) );
			while ( self MeleeButtonPressed() )
			{
				WAIT_SERVER_FRAME;
			}
		}
		WAIT_SERVER_FRAME;
	}
}

function next_area( zone )
{
	if ( IsDefined( zone ) )
	{
		foreach ( i, spot in level.ravine_jumps )
		{
			if ( spot.script_noteworthy + "_zone" == zone )
			{
				return level.ravine_jumps[ ( i + 1 ) % level.ravine_jumps.size ];
			}
		}
	}
	return level.ravine_jumps[ 0 ];
}

function jump_to( spot )
{
	ravine_rounds::open_up_to( spot.script_noteworthy ); // or the game kills a player in a closed area
	self SetVelocity( ( 0, 0, 0 ) );
	self SetOrigin( spot.origin );
	self SetPlayerAngles( spot.angles );
}

function wait_for_test()
{
	self endon( "disconnect" );
	self endon( "ravine_dev" );
	IPrintLnBold( "TEST ready " + self.origin );
	while ( true )
	{
		if ( self UseButtonPressed() && self ReloadButtonPressed() && self JumpButtonPressed() )
		{
			self walk();
			return;
		}
		if ( self UseButtonPressed() && self ReloadButtonPressed() && self SecondaryOffhandButtonPressed() )
		{
			self views();
			return;
		}
		WAIT_SERVER_FRAME;
	}
}

function announce_areas()
{
	self endon( "disconnect" );
	self endon( "ravine_dev" );
	names = [];
	foreach ( spot in level.ravine_jumps )
	{
		names[ spot.script_noteworthy + "_zone" ] = spot.script_string;
	}
	last = "";
	while ( true )
	{
		zone = self zm_zonemgr::get_player_zone();
		if ( IsDefined( zone ) && zone != last && IsDefined( names[ zone ] ) )
		{
			last = zone;
			IPrintLnBold( names[ zone ] );
		}
		wait 0.25;
	}
}

function in_order( name )
{
	sorted = [];
	foreach ( spot in struct::get_array( name, "targetname" ) )
	{
		sorted[ Int( spot.script_int ) ] = spot;
	}
	return sorted;
}

// No zombies and no harm while a test walks or takes pictures.
function leave_alone()
{
	self endon( "disconnect" );
	self EnableInvulnerability();
	self.ignoreme = true;
	while ( true )
	{
		level flag::clear( "spawn_zombies" );
		foreach ( zombie in zombie_utility::get_round_enemy_array() )
		{
			zombie Delete();
		}
		wait 0.5;
	}
}

// The player moves by the game's own walking, so a gap or a ledge that stops a real player stops this one too.
function walk()
{
	self endon( "disconnect" );
	path = in_order( "ravine_walk" );
	stuck = 0;
	circle = struct::get( "ready_circle", "targetname" );
	self thread leave_alone();
	ravine_rounds::open_up_to( "boss" ); // the walk goes everywhere
	foreach ( gate in GetEntArray( "library_gate", "targetname" ) )
	{
		gate thread ravine_arena::open_gate();
	}
	IPrintLnBold( "TEST walk" );
	moving = ( 0, 0, 0 );
	while ( Length( ( moving[0], moving[1], 0 ) ) < 50 ) // sideways only: the start keys make the player hop
	{
		moving = self GetVelocity();
		WAIT_SERVER_FRAME; // the log reaches play.py seconds late, so the forward key does too
	}
	for ( i = 0; i < path.size; i++ )
	{
		if ( IsDefined( path[ i ].script_noteworthy ) ) // the way here cannot be walked, such as the drop
		{
			self.ravine_ledge = level.ravine_ledges.size - 1; // or the drop would count this as a fall
			self SetVelocity( ( 0, 0, 0 ) );
			self SetOrigin( path[ i ].origin + ( 0, 0, 8 ) );
			WAIT_SERVER_FRAME;
		}
		best = 100000;
		progress = GetTime();
		while ( true )
		{
			if ( IsDefined( circle ) && Distance2D( self.origin, circle.origin ) < 40 )
			{
				circle = undefined;
				self SetMoveSpeedScale( 0 );
				wait 10; // the boss door: 5 s in the circle, 4 s to slide open
				self SetMoveSpeedScale( 1 );
				progress = GetTime();
			}
			to = path[ i ].origin - self.origin;
			left = Length( ( to[0], to[1], 0 ) );
			if ( left < 60 ) // a soul box may stand on the spot itself
			{
				if ( Abs( to[2] ) > 40 )
				{
					stuck++;
					IPrintLnBold( "TEST wrong height at point " + i + " " + self.origin );
				}
				break;
			}
			if ( left < best - 8 )
			{
				best = left;
				progress = GetTime();
			}
			else if ( GetTime() - progress > 3000 )
			{
				stuck++;
				IPrintLnBold( "TEST stuck before point " + i + " at " + self.origin );
				self SetOrigin( path[ i ].origin + ( 0, 0, 8 ) );
				break;
			}
			turn = AngleClamp180( VectorToAngles( to )[1] - self GetPlayerAngles()[1] );
			step = math_limit( turn, 9 );
			self SetPlayerAngles( ( 4, self GetPlayerAngles()[1] + step, 0 ) );
			WAIT_SERVER_FRAME;
		}
	}
	IPrintLnBold( "TEST walk done, stuck " + stuck + ", health " + self.health );
}

function math_limit( value, most )
{
	if ( value > most )
	{
		return most;
	}
	if ( value < 0 - most )
	{
		return 0 - most;
	}
	return value;
}

function views()
{
	self endon( "disconnect" );
	self thread leave_alone();
	IPrintLnBold( "TEST views" );
	self FreezeControls( true );
	self DisableWeapons();
	self HideViewModel();
	self SetClientUIVisibilityFlag( "hud_visible", 0 );
	self SetClientUIVisibilityFlag( "weapon_hud_visible", 0 );
	camera = Spawn( "script_model", self.origin );
	camera SetModel( "tag_origin" );
	foreach ( view in in_order( "ravine_view" ) )
	{
		camera.origin = view.origin;
		camera.angles = view.angles;
		self CameraSetPosition( camera );
		self CameraSetLookAt();
		self CameraActivate( true );
		IPrintLnBold( "TEST view " + view.script_noteworthy );
		wait 8; // the text needs time to fade
	}
	IPrintLnBold( "TEST views done" );
}
