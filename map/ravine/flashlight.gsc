function cut_light_init()
{
	clientfield::register( "toplayer", "cut_beam", VERSION_SHIP, 1, "int" );
	callback::on_spawned( &cut_light_spawn );
}

function cut_set_light( state )
{
	self.cut_beam = state;
	self clientfield::set_to_player( "cut_beam", state );
}

function cut_toggle_light()
{
	self cut_set_light( 1 - self.cut_beam );
}

function cut_light_spawn()
{
	self notify( "cut_light_reset" );
	self thread cut_light_input();
}

function cut_light_input()
{
	self endon( "disconnect" );
	self endon( "cut_light_reset" );
	level endon( "end_game" );
	self cut_set_light( 0 );
	last_press = -1000;
	held = false;
	while ( IsAlive( self ) )
	{
		pressed = self UseButtonPressed();
		if ( pressed && !held )
		{
			now = GetTime();
			if ( now - last_press <= 400 )
			{
				self cut_toggle_light();
				last_press = -1000;
			}
			else
				last_press = now;
		}
		held = pressed;
		wait 0.05;
	}
	self cut_set_light( 0 );
}
