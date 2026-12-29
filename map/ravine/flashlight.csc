#precache( "client_fx", "cut/flashlight" );

function cut_light_init()
{
	clientfield::register( "toplayer", "cut_beam", VERSION_SHIP, 1, "int", &cut_light_changed, !CF_HOST_ONLY, CF_CALLBACK_ZERO_ON_NEW_ENT );
}

function cut_light_changed( client, old_value, new_value, new_ent, initial_snap, field, demo_jump )
{
	if ( IsDefined( self.cut_beam_fx ) )
	{
		DeleteFX( client, self.cut_beam_fx );
		self.cut_beam_fx = undefined;
	}
	if ( new_value )
		self.cut_beam_fx = PlayFXOnCamera( client, "cut/flashlight", ( 10, -3, -4 ), ( 1, 0, -0.05 ), ( 0.05, 0, 1 ) );
}
