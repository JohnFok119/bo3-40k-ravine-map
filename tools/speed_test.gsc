// Only in the test map that tools/speed_test.py builds: a player who cannot be hurt among 24 zombies, at the busiest places, for a
// look at the frame rate. In the arena one zombie dies every second, so the most blood pools and lights there can be are lit.
#using scripts\codescripts\struct;
#using scripts\shared\ai\zombie_utility;
#using scripts\shared\callbacks_shared;
#using scripts\shared\flag_shared;

#insert scripts\shared\shared.gsh;

#using scripts\zm\_zm;
#using scripts\zm\ravine\rounds;

#define ZOMBIES			24
#define MEASURE			9	// seconds
#define FILL_LIMIT		40000

#namespace speed_test;

function main()
{
	callback::on_spawned( &run );
}

function run()
{
	self endon( "disconnect" );
	level flag::wait_till( "initial_blackscreen_passed" );
	self EnableInvulnerability();
	self FreezeControls( true );
	level.func_get_zombie_spawn_delay = &short_delay;
	level.zombie_vars[ "zombie_spawn_delay" ] = 0.1;
	level thread endless();
	IPrintLnBold( "TEST ready" );
	self measure( "landing", ( 1500, 0, 8 ), false );
	ravine_rounds::open_up_to( "pit" );
	self measure( "cliff", ( 4600, 0, 8 ), false );
	ravine_rounds::open_up_to( "arena" );
	level flag::set( "descent_done" ); // the boxes and clearings are there from then on
	wait 0.5;
	self measure( "arena", level.ravine_arena_clearings[ "c3" ].origin + ( 110, 0, 8 ), true );
	IPrintLnBold( "TEST done" );
}

function short_delay( n_round )
{
	return 0.1;
}

function endless()
{
	while ( true )
	{
		level.zombie_total = 50;
		wait 0.5;
	}
}

function measure( name, spot, kill )
{
	foreach ( zombie in zombie_utility::get_round_enemy_array() )
	{
		zombie DoDamage( zombie.health + 666, zombie.origin );
	}
	self SetOrigin( spot );
	began = GetTime();
	while ( zombie_utility::get_round_enemy_array().size < ZOMBIES && GetTime() - began < FILL_LIMIT )
	{
		wait 0.1;
	}
	wait 3; // they gather
	IPrintLnBold( "TEST place " + name + " zombies " + zombie_utility::get_round_enemy_array().size );
	began = GetTime();
	last = 0;
	while ( GetTime() - began < MEASURE * 1000 )
	{
		self SetPlayerAngles( ( 5, self GetPlayerAngles()[ 1 ] + 2, 0 ) );
		if ( kill && GetTime() - last > 1000 )
		{
			last = GetTime();
			victim = zombie_utility::get_round_enemy_array()[ 0 ];
			if ( IsDefined( victim ) )
			{
				victim DoDamage( victim.health + 666, victim.origin, self );
			}
		}
		WAIT_SERVER_FRAME;
	}
	IPrintLnBold( "TEST left " + name );
}
