// Only in the test map that tools/wallrun_test.py builds. The script steers and says when a jump may happen;
// the running, jumping and wall-running are the game's own, driven by the keys wallrun_test.py presses.
#using scripts\codescripts\struct;
#using scripts\shared\callbacks_shared;
#using scripts\shared\flag_shared;

#insert scripts\shared\shared.gsh;

#namespace wallrun_test;

function main()
{
	SetDvar( "wallrun_enabled", 1 ); // before anybody spawns; _zm.gsc has switched it off by now
	callback::on_spawned( &run );
}

function say( text )
{
	IPrintLnBold( "TEST " + text );
}

function run()
{
	self endon( "disconnect" );
	level flag::wait_till( "initial_blackscreen_passed" );
	self AllowWallRun( false );
	self AllowJump( false );
	foreach ( name in Array( __DVARS__ ) )
	{
		say( "dvar " + name + " = " + GetDvarString( name, "?" ) );
		wait 0.05;
	}
	while ( self GetNormalizedMovement()[0] < 0.5 )
	{
		WAIT_SERVER_FRAME;
	}
	trials = struct::get_array( "wallrun_trial", "targetname" );
	for ( i = 0; i < trials.size; i++ )
	{
		foreach ( trial in trials )
		{
			if ( Int( trial.script_int ) == i )
			{
				self one( i, trial );
			}
		}
	}
	say( "wallrun done" );
}

// radius: width of the crack. height: milliseconds on a wall before jumping off, 0 to never jump off.
// script_string: settings for this trial, "name value name value". angles: how steeply the player heads for the wall.
function one( id, trial )
{
	hold = Int( trial.height );
	settings = StrTok( trial.script_string, " " );
	for ( i = 0; i < settings.size; i += 2 )
	{
		SetDvar( settings[ i ], settings[ i + 1 ] );
	}
	self SetVelocity( ( 0, 0, 0 ) );
	self SetOrigin( trial.origin );
	self SetPlayerAngles( ( 0, 0, 0 ) );
	self AllowJump( false );
	self AllowWallRun( false );
	self SetMoveSpeedScale( 1 );
	while ( self.origin[0] < -300 )
	{
		WAIT_SERVER_FRAME;
	}
	sprinting = self IsSprinting();
	if ( !sprinting )
	{
		self SetMoveSpeedScale( 1.5 ); // the sprint key did not get through: at least the speed is right
	}
	while ( self.origin[0] < -120 )
	{
		WAIT_SERVER_FRAME;
	}
	side = 1; // 1 is the left wall, -1 the right one
	self SetPlayerAngles( ( 0, trial.angles[1], 0 ) );
	while ( self.origin[0] < -70 )
	{
		WAIT_SERVER_FRAME;
	}
	self AllowJump( true );
	lines = [];
	samples = "";
	count = 0;
	began = GetTime();
	on_wall = false;
	since = 0;
	jumped = false;
	hops = 0;
	while ( GetTime() - began < 9000 )
	{
		now = GetTime();
		self AllowWallRun( true );
		running = self IsWallRunning();
		if ( !jumped && self IsOnGround() && self.origin[0] > -30 ) // no key press came in time
		{
			v = self GetVelocity();
			self SetVelocity( ( v[0], v[1], 250 ) );
			lines[ lines.size ] = "jump by script";
		}
		if ( !jumped && !self IsOnGround() )
		{
			jumped = true;
		}
		if ( running && !on_wall )
		{
			hops++;
			since = now;
			side = ( self GetWallRunWallNormal()[1] < 0 ? 1 : -1 );
			self SetPlayerAngles( ( 0, 0, 0 ) );
			self AllowJump( false ); // stay on until it is time; a wall-runner counts as standing on the ground
			lines[ lines.size ] = "on " + side + self state( now - began );
		}
		if ( !running && on_wall )
		{
			lines[ lines.size ] = "off after " + ( now - since ) + self state( now - began );
		}
		if ( running && hold && now - since >= hold )
		{
			self SetPlayerAngles( ( 0, -45 * side, 0 ) );
			self AllowJump( true );
		}
		on_wall = running;
		if ( count % 2 == 0 )
		{
			samples += self state( now - began ) + ( running ? " w" : " a" ) + ( self JumpButtonPressed() ? "j;" : ";" );
		}
		count++;
		if ( count % 8 == 0 )
		{
			lines[ lines.size ] = "s" + samples;
			samples = "";
		}
		if ( jumped && now - began > 900 && ( self IsOnGround() && !running || self.origin[0] > 5900 || self.origin[2] < 400 ) )
		{
			break;
		}
		WAIT_SERVER_FRAME;
	}
	lines[ lines.size ] = "end hops " + hops + self state( GetTime() - began );
	self SetVelocity( ( 0, 0, 0 ) ); // back up before the landing hurts
	self SetOrigin( trial.origin );
	say( "trial " + id + " width " + trial.radius + " hold " + hold + " sprint " + sprinting + " towards " + trial.angles[1] + " " + trial.script_string );
	foreach ( line in lines )
	{
		say( id + " " + line );
		wait 0.05;
	}
}

function state( time )
{
	v = self GetVelocity();
	return " " + time + " " + Int( self.origin[0] ) + " " + Int( self.origin[1] ) + " " + Int( self.origin[2] ) + " " + Int( v[0] ) + " " + Int( v[1] ) + " " + Int( v[2] );
}
