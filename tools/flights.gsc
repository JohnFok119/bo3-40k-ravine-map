// Only in the map that tools/flights.py builds: flies a camera along the paths it wrote, one flight per press of Use.
#using scripts\codescripts\struct;
#using scripts\shared\callbacks_shared;
#using scripts\shared\flag_shared;

#insert scripts\shared\shared.gsh;

#using scripts\zm\ravine\arena;

#namespace flights;

function main()
{
	callback::on_spawned( &run );
}

function say( text )
{
	IPrintLn( "TEST " + text );
}

function run()
{
	self endon( "disconnect" );
	level flag::wait_till( "initial_blackscreen_passed" );
	self EnableInvulnerability();
	self DisableWeapons();
	self HideViewModel();
	self SetClientUIVisibilityFlag( "hud_visible", 0 );
	self SetClientUIVisibilityFlag( "weapon_hud_visible", 0 );
	camera = Spawn( "script_model", self.origin );
	camera SetModel( "tag_origin" );
	foreach ( first in struct::get_array( "flight_start", "targetname" ) )
	{
		points = [];
		foreach ( point in struct::get_array( first.script_noteworthy, "targetname" ) )
		{
			points[ Int( point.script_int ) ] = point;
		}
		camera.origin = points[ 0 ].origin;
		camera.angles = points[ 0 ].angles;
		self CameraSetPosition( camera );
		self CameraSetLookAt();
		self CameraActivate( true );
		wait 7; // printed text has to be gone before the film starts
		while ( !self UseButtonPressed() )
		{
			if ( GetTime() % 5000 < 50 )
			{
				IPrintLn( "TEST flight waits " + first.script_noteworthy );
				wait 0.1;
			}
			WAIT_SERVER_FRAME;
		}
		wait 1;
		kills = []; // printed after the film, so the text is not in it
		if ( first.script_noteworthy == "blood" )
		{
			level flag::set( "descent_done" );
			WAIT_SERVER_FRAME;
		}
		for ( i = 1; i < points.size; i++ )
		{
			camera MoveTo( points[ i ].origin, __STEP__ );
			camera RotateTo( points[ i ].angles, __STEP__ );
			if ( first.script_noteworthy == "blood" && i % 6 == 0 && i + 6 < points.size )
			{
				spot = points[ i + 6 ].origin; // where the camera will be in a moment, so the marks lie ahead
				ravine_arena::fake_kill( ( spot[ 0 ], spot[ 1 ], __DEEP__ ) );
				aim = ravine_arena::next_step( spot );
				full = 0;
				foreach ( box in level.ravine_arena_boxes )
				{
					full += box.kills;
				}
				kills[ kills.size ] = "KILL at " + spot + " points to " + aim + " kills in boxes " + full;
			}
			wait __STEP__;
		}
		wait 1;
		say( "flight over " + first.script_noteworthy );
		foreach ( line in kills )
		{
			wait 0.1;
			say( line );
		}
		wait 1;
	}
	say( "flights done" );
}
