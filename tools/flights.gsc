// Only in the map that tools/flights.py builds: flies a camera along the paths it wrote, one flight per press of Use.
#using scripts\codescripts\struct;
#using scripts\shared\callbacks_shared;
#using scripts\shared\flag_shared;

#insert scripts\shared\shared.gsh;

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
				say( "flight waits " + first.script_noteworthy );
				wait 0.1;
			}
			WAIT_SERVER_FRAME;
		}
		wait 1;
		for ( i = 1; i < points.size; i++ )
		{
			camera MoveTo( points[ i ].origin, __STEP__ );
			camera RotateTo( points[ i ].angles, __STEP__ );
			wait __STEP__;
		}
		wait 1;
		say( "flight over " + first.script_noteworthy );
		wait 1;
	}
	say( "flights done" );
}
