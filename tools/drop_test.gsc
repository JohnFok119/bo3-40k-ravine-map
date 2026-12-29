// Only in the test map that tools/drop_test.py builds. The script steers; running, jumping and wall-running are the game's own,
// driven by the keys drop_test.py presses. The rules of the drop are the real ones from drop.gsc.
#using scripts\codescripts\struct;
#using scripts\shared\callbacks_shared;
#using scripts\shared\flag_shared;

#insert scripts\shared\shared.gsh;

#using scripts\zm\ravine\arena;
#using scripts\zm\ravine\rounds;

#namespace drop_test;

function main()
{
	callback::on_spawned( &run );
}

function run()
{
	self endon( "disconnect" );
	level flag::wait_till( "initial_blackscreen_passed" );
	ravine_rounds::open_up_to( "pit" ); // a player in a closed area is killed
	self.lines = [];
	self AllowJump( false );
	IPrintLnBold( "TEST ready" );
	while ( self GetNormalizedMovement()[ 0 ] < 0.5 )
	{
		WAIT_SERVER_FRAME;
	}
	foreach ( away in Array( __AWAY__ ) )
	{
		self descend( away );
		wait 0.5;
	}
	self one_wall( 0 );
	self one_wall( 45 );
	self fill_boxes();
	foreach ( line in self.lines ) // after the runs, so the text is not in the film
	{
		IPrintLnBold( "TEST " + line );
		wait 0.05;
	}
	IPrintLnBold( "TEST done" );
}

function note( text )
{
	v = self GetVelocity();
	self.lines[ self.lines.size ] = text + " at " + Int( self.origin[ 0 ] ) + " " + Int( self.origin[ 1 ] ) + " " + Int( self.origin[ 2 ] )
		+ " speed " + Int( v[ 0 ] ) + " " + Int( v[ 1 ] ) + " " + Int( v[ 2 ] ) + " time " + GetTime();
}

// away: how far from "along the wall" the player looks when jumping across, in degrees.
function descend( away )
{
	top = level.ravine_ledges[ 0 ];
	self SetVelocity( ( 0, 0, 0 ) );
	self SetOrigin( ( 6420, top.origin[ 1 ], 8 ) );
	self SetPlayerAngles( ( 5, 0, 0 ) );
	self.ravine_ledge = 0;
	self.health = self.maxhealth; // a fall before this one left 1, and a red screen in the film
	falls = self.ravine_falls;
	note( "start " + away );
	for ( i = 0; i < level.ravine_ledges.size - 1; i++ )
	{
		if ( !self one_run( i, away, falls ) )
		{
			note( "FAILED " + away + " run " + i + " health " + self.health );
			return;
		}
		note( "ledge " + ( i + 1 ) );
	}
	note( "BOTTOM " + away + " health " + self.health + " down " + level flag::get( "descent_done" ) );
}

function one_run( i, away, falls )
{
	ledge = level.ravine_ledges[ i ];
	way = ( i % 2 == 0 ? 1 : -1 ); // 1 east, -1 west
	along = ( way > 0 ? 0 : 180 );
	edge = ledge.origin[ 0 ] + way * ledge.radius;
	middle = ledge.origin[ 1 ];
	// Turn round first, then head for the north wall.
	if ( i > 0 )
	{
		self walk_to( ( edge - way * 190, middle + 20, 0 ), falls );
	}
	self walk_to( ( edge - way * 130, middle + 85, 0 ), falls );

	stage = "take off";
	began = GetTime();
	last = "";
	while ( GetTime() - began < 9000 )
	{
		if ( self.ravine_falls != falls )
		{
			return false;
		}
		running = self IsWallRunning();
		grounded = self IsOnGround() && !running;
		north = ( running && self GetWallRunWallNormal()[ 1 ] < 0 );
		now = ( running ? ( north ? "north" : "south" ) : ( grounded ? "ground" : "air" ) );
		if ( now != last )
		{
			note( i + " " + now );
			last = now;
		}
		if ( self.ravine_ledge > i )
		{
			self AllowJump( false );
			return true;
		}
		if ( running && north )
		{
			stage = "across";
		}
		if ( running && !north )
		{
			stage = "land";
		}
		turn = 15;
		if ( stage == "take off" )
		{
			look = along + way * 25;
			if ( ( self.origin[ 0 ] - edge ) * way > -70 )
			{
				self AllowJump( true );
			}
			if ( grounded && ( self.origin[ 0 ] - edge ) * way > -20 ) // no key press came in time
			{
				v = self GetVelocity();
				self SetVelocity( ( v[ 0 ], v[ 1 ], 250 ) );
				note( i + " jump by script" );
			}
		}
		else if ( stage == "across" )
		{
			// Off the wall without a push across: the key came before the turn. Back to the wall and again.
			missed = !running && self GetVelocity()[ 1 ] > -60;
			look = ( missed ? along + way * 25 : along - way * away );
			turn = 180; // at once, the next key press comes within a tenth of a second
		}
		else
		{
			look = along;
		}
		self look_at( look, turn );
		WAIT_SERVER_FRAME;
	}
	return false;
}

// Tries to cheat on the second run: from the first ledge along the south wall only, never crossing. The south strip there
// belongs to the run above. last_look: degrees away from the wall for the last jump, off the end of the strip.
function one_wall( last_look )
{
	ledge = level.ravine_ledges[ 1 ];
	falls = self.ravine_falls;
	self SetVelocity( ( 0, 0, 0 ) );
	self SetOrigin( ledge.origin + ( 100, -20, 8 ) );
	self SetPlayerAngles( ( 5, 180, 0 ) );
	self.ravine_ledge = 1;
	self.health = self.maxhealth;
	edge = ledge.origin[ 0 ] - ledge.radius;
	self walk_to( ( edge + 130, ledge.origin[ 1 ] - 85, 0 ), falls );
	began = GetTime();
	runs = 0;
	was = false;
	while ( GetTime() - began < 6000 && self.ravine_falls == falls && self.ravine_ledge == 1 )
	{
		if ( self.origin[ 0 ] < edge + 70 )
		{
			self AllowJump( true );
		}
		running = self IsWallRunning();
		if ( running && !was )
		{
			runs++;
			note( "cheat on wall" );
		}
		was = running;
		look = ( runs ? 180 : 205 );
		if ( runs && self.origin[ 0 ] < level.ravine_ledges[ 2 ].origin[ 0 ] + level.ravine_ledges[ 2 ].radius + 480 )
		{
			look = 180 - last_look;
		}
		self look_at( look, 60 );
		WAIT_SERVER_FRAME;
	}
	note( "CHEAT " + last_look + " wall-runs " + runs + " reached ledge " + self.ravine_ledge + " falls " + ( self.ravine_falls - falls ) );
}

function walk_to( spot, falls )
{
	self AllowJump( false );
	began = GetTime();
	while ( GetTime() - began < 4000 && self.ravine_falls == falls )
	{
		to = spot - self.origin;
		if ( Length( ( to[ 0 ], to[ 1 ], 0 ) ) < 40 )
		{
			return;
		}
		self look_at( VectorToAngles( ( to[ 0 ], to[ 1 ], 0 ) )[ 1 ], 18 );
		WAIT_SERVER_FRAME;
	}
}

function look_at( yaw, most )
{
	turn = AngleClamp180( yaw - self GetPlayerAngles()[ 1 ] );
	turn = math_limit( turn, most );
	self SetPlayerAngles( ( 5, self GetPlayerAngles()[ 1 ] + turn, 0 ) );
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

// Pretended kills: only the box that is awake may take them, and the fourth full box clears the arena.
function fill_boxes()
{
	self AllowJump( false );
	level flag::set( "descent_done" );
	wait 0.5;
	order = "";
	foreach ( box in level.ravine_arena_boxes )
	{
		order += " " + box.name;
	}
	self.lines[ self.lines.size ] = "order" + order;
	for ( i = 0; i < level.ravine_arena_boxes.size; i++ )
	{
		box = level.ravine_arena_boxes[ i ];
		if ( i + 1 < level.ravine_arena_boxes.size ) // a kill at a box that still sleeps
		{
			ravine_arena::fake_kill( level.ravine_arena_boxes[ i + 1 ].origin );
		}
		for ( kill = 0; kill < 10; kill++ )
		{
			self.lines[ self.lines.size ] = "kill " + ( kill + 1 ) + " turn " + level.ravine_arena_turn + " cleared " + level flag::get( "dark_cleared" );
			ravine_arena::fake_kill( box.origin );
			wait 0.05;
		}
		self.lines[ self.lines.size ] = "box " + box.name + " kills " + box.kills + " turn " + level.ravine_arena_turn + " cleared "
			+ level flag::get( "dark_cleared" ) + " box at " + box.origin;
	}
}
